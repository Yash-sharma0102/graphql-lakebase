# GraphQL.Delta.API — Service Reference

Snapshot of the service as it stands. Covers everything running on Lakebase today. Excludes silver-table dependent resolvers (`team_roles`, `roles_with_personas`) — those are deferred until the silver graph tables are synced.

---

## 1. Overview

A FastAPI + Strawberry-GraphQL service over **Lakebase (managed PostgreSQL)**, exposing tenant-scoped reads of Modutecture security/permissions data.

| | |
|---|---|
| **Service name** | `GraphQL.Delta.API` |
| **Role in system** | Internal backend, invoked via DAPR from `Modutecture.API` gateway. Not directly exposed to clients. |
| **Data backend** | Lakebase Postgres 17 (Azure South Central US, serverless compute). |
| **Origin of data** | Databricks Delta Gold tables, synced via Spark JDBC. |
| **Runtime** | Python, FastAPI, Strawberry, `psycopg2`. |
| **Status** | All gold-data resolvers operational. Two graph-data resolvers deferred. |

---

## 2. Architecture

```
   ┌─────────────────────────┐
   │   Modutecture.API       │   external gateway (port 8082)
   │   (controllers, auth)   │
   └────────────┬────────────┘
                │  DAPR service invocation
                │  "controller/method"
                ▼
   ┌─────────────────────────────────────┐
   │   GraphQL.Delta.API   (port 8000)   │  this service
   │   FastAPI + Strawberry              │
   │   ├─ Auth: X-Tenant-ID resolver     │
   │   ├─ Permission classes (gate)      │
   │   ├─ GraphQL schema + resolvers     │
   │   └─ psycopg2 pool + ping           │
   └────────────┬────────────────────────┘
                │  Postgres wire protocol (SSL)
                ▼
   ┌─────────────────────────┐
   │   Lakebase (Postgres)   │
   │   public.* (Gold tables)│
   └─────────────────────────┘
              ▲
              │   Spark JDBC sync (Databricks notebook)
              │
   ┌─────────────────────────┐
   │   Databricks Delta      │
   │   dbrix_m9e_scus.       │
   │     dev_gold.*          │
   └─────────────────────────┘
```

**Process layout in the worktree:**

```
app/
├── main.py              FastAPI app + lifecycle + health endpoints
├── config.py            Pydantic Settings (reads .env)
├── auth/
│   ├── tenant.py        TenantContext + TENANT_REGISTRY + resolve_tenant
│   └── __init__.py
├── database/
│   ├── connection.py    Pool init + get_connection + fetch_all/one
│   └── queries.py       SQL templates (SecurityQueries, etc.)
└── graphql/
    ├── schema.py        Strawberry schema assembly
    ├── types.py         GraphQL types + row→type mappers
    ├── resolvers.py     Query class + 23 resolvers
    └── permissions.py   IsAuthenticated, IsInternalTenant
```

`lakebase_service/` is a parallel lean prototype used only for the Day-1 connectivity smoke test. **It is not the runtime service** — the production-equivalent path is `app/`.

---

## 3. Data sources

### Gold tables in Lakebase (synced from Delta)

| Table | Row count | Used by |
|---|---:|---|
| `public.company_security_overview` | 15,365 | `security_grants`, `users_with_right`, `companies`, `teams`, `users`, `roles`, `rights`, `stats(table='security')`, `user_access` |
| `public.rights_matrix` | 5,401 | `rights_matrix`, `available_right_urls`, `stats(table='rights')`, `user_access` |
| `public.user_backbone` | 1,227 | `user_backbone`, `users_with_persona`, `programs`, `projects`, `personas`, `backbone_stats`, `team_associations` |
| `public.user_rights_context` | 201,319 | `user_rights_context`, `categories`, `role_rights`, `rights_with_groups`, `user_rights_context_stats` |
| `public.right_groups` | 27 | `right_groups` |

Schema in Lakebase: `public`. Catalog: `databricks_postgres`.

### Sync mechanism (current)

A Spark cell in a Databricks notebook reads from `dbrix_m9e_scus.dev_gold.<table>`, serialises any `array`/`struct`/`map` columns to JSON strings, and writes via JDBC with `mode="overwrite"` to `public.<table>`.

No CDC/incremental sync today — every refresh is a full overwrite. Acceptable for read-mostly reference data at current volumes.

---

## 4. Configuration

### `.env` (at worktree root)

Read by [`app/config.py`](app/config.py) via `pydantic-settings`.

```
LAKEBASE_HOST=ep-round-dream-ebs34iwp.database.southcentralus.azuredatabricks.net
LAKEBASE_PORT=5432
LAKEBASE_DB=databricks_postgres
LAKEBASE_USER=full_table_access_yash
LAKEBASE_PASSWORD=<role password from Lakebase Reset password dialog>
LAKEBASE_SCHEMA=public

API_HOST=0.0.0.0
API_PORT=8000
DEBUG=true
```

### Auth: role-based, not JWT

Initial development used a Databricks user-token JWT (`LAKEBASE_USER=yash.sharma@statusneo.com`). The JWT expires every ~1 hour — unworkable for a long-running service.

Replaced with a dedicated **Postgres role** `full_table_access_yash` (created in Lakebase via the Connect dialog) with a stable password. The service now authenticates as that role and the password does not rotate.

### Settings exposed

`app/config.py` exposes the connection parameters plus convenience properties:

```python
settings.company_security_table      # "public.company_security_overview"
settings.rights_matrix_table         # "public.rights_matrix"
settings.user_backbone_table         # "public.user_backbone"
settings.user_rights_context_table   # "public.user_rights_context"
settings.right_groups_table          # "public.right_groups"
```

The earlier silver-table properties (`graph_vertices_table`, `graph_edges_table`) were removed in the Day-1 migration and not re-added. They will return when silver-table work resumes.

---

## 5. Connection management

[`app/database/connection.py`](app/database/connection.py) maintains a single module-level `psycopg2.pool.ThreadedConnectionPool` (`minconn=1`, `maxconn=10`).

### Three pieces

1. **`_pool` (module variable)** — holds the pool object. Starts as `None`.
2. **`_get_pool()` (lazy initialiser)** — double-checked locking pattern. Creates the pool exactly once on first use, then returns the existing one without touching the lock.
3. **`get_connection()` (context manager)** — borrows a connection, **pings with `SELECT 1` before yielding**, replaces it if the ping fails, returns it to the pool on exit. If the caller's query raises, the connection is closed rather than recycled (it may be in an aborted-transaction state).

### Why the ping

Lakebase's serverless compute **auto-sleeps when idle** and silently drops connections. Pooled connections become zombies — psycopg2 still thinks they're open, but the next query fails with `SSL connection has been closed unexpectedly`.

The ping detects this in ~5–10 ms and gets a fresh connection before the caller ever sees an error.

### Cold-start cost

| Stage | Laptop | In-region (Azure SCUS) |
|---|---|---|
| First connect (TLS + auth) | ~3 s | ~1.2 s |
| Subsequent query (warm pool) | ~250 ms (network-bound) | ~10–50 ms |
| Ping overhead per request | ~5–10 ms | ~5–10 ms |

The ~250 ms laptop floor is **network latency to South Central US**, not Postgres. Once the service is co-located in the same Azure region, query times drop into the tens of milliseconds (verified via Databricks notebook against the same tables).

---

## 6. Auth & tenant model

### Header-based identification

Every request must include an `X-Tenant-ID` header. [`app/auth/tenant.py`](app/auth/tenant.py) resolves it against `TENANT_REGISTRY`:

```python
TENANT_REGISTRY = {
    "internal": {"company_ref": None, "is_internal": True},
    # External tenants would be added here, e.g.:
    # "acme_corp": {"company_ref": "ACME_001", "is_internal": False},
}
```

The registry is **hardcoded today** — a real implementation will load from a tenant table or secret store. See §11.

### `TenantContext`

Resolved tenant data attached to every GraphQL request context:

```python
@dataclass
class TenantContext:
    tenant_id: str
    company_ref: Optional[str]    # None for internal tenants
    is_internal: bool

    def can_access(self, resolver_name) -> bool
    def effective_company_ref(self, requested_ref) -> Optional[str]
```

`effective_company_ref()` is the **tenant isolation enforcement point**: for external tenants it ignores the caller's requested `company_ref` and returns the tenant's own. Internal tenants pass through unchanged.

### Permission classes

[`app/graphql/permissions.py`](app/graphql/permissions.py)

| Class | Effect |
|---|---|
| `IsAuthenticated` | Rejects requests with missing/unknown `X-Tenant-ID`. Applied to every resolver. |
| `IsInternalTenant` | Restricts to internal tenants only. Applied to cross-company aggregates and "all data" admin queries. |

### Internal-only resolvers

These five reveal cross-company structural or aggregate data and require `IsInternalTenant`:

- `team_roles` *(deferred — silver dependency)*
- `role_rights`
- `team_associations`
- `roles_with_personas` *(deferred — silver dependency)*
- `user_rights_context_stats`
- `backbone_stats`

---

## 7. GraphQL surface

The service exposes 23 working resolvers (plus 2 deferred). All require `X-Tenant-ID`.

### 7.1 Security grants

| Resolver | Args | Returns |
|---|---|---|
| `securityGrants` | `companyRef?`, `teamRef?`, `userRef?`, `limit=1000` | `[SecurityGrant]` — joined company/team/user/role/right rows |
| `usersWithRight` | `rightUrl`, `limit=1000` | `[SecurityGrant]` — users who hold a specific right |
| `userAccess` | `userRef` | `UserAccess` — combined security grants + rights matrix for one user |
| `stats` | `table='security' \| 'rights'` | `TableStats` — counts |

### 7.2 Catalog (lists for dropdowns)

| Resolver | Args | Returns |
|---|---|---|
| `companies` | — | `[Company]` (filtered by tenant for external) |
| `teams` | `companyId?` | `[Team]` |
| `users` | `teamId?`, `limit=1000` | `[User]` |
| `roles` | — | `[Role]` |
| `rights` | — | `[Right]` |

### 7.3 Rights matrix

| Resolver | Args | Returns |
|---|---|---|
| `rightsMatrix` | `rightUrls`, `userEmail?`, `limit=1000` | `RightsMatrixResult` — long format (`grants`) + wide format (`matrix`) pivot |
| `availableRightUrls` | — | `[String]` — every distinct right URL |

> **Note:** the wide-format pivot in `RightsMatrixQueries.matrix_wide` uses MySQL-style backtick-quoted column aliases. Postgres uses `"..."`. This will fail when called against Lakebase. Tracked as an open item — fix is one `replace_all`. See §11.

### 7.4 User backbone (org hierarchy)

| Resolver | Args | Returns |
|---|---|---|
| `userBackbone` | `userRef?`, `teamRef?`, `programRef?`, `companyRef?`, `projectRef?`, `limit=1000` | `[UserBackbone]` |
| `usersWithPersona` | `personaRef`, `limit=1000` | `[UserBackbone]` |
| `programs` | — | `[Program]` |
| `projects` | — | `[Project]` |
| `personas` | — | `[Persona]` |
| `backboneStats` | *(internal only)* | `BackboneStats` |

### 7.5 User rights context (full role/right/category)

| Resolver | Args | Returns |
|---|---|---|
| `userRightsContext` | `userRef?`, `teamRef?`, `companyRef?`, `roleRef?`, `rightRef?`, `categoryRef?`, `accessType?`, `programRef?`, `projectRef?`, `limit=1000` | `[UserRightsContext]` |
| `categories` | — | `[Category]` |
| `userRightsContextStats` | *(internal only)* | `UserRightsContextStats` |

### 7.6 All-data (admin views)

| Resolver | Args | Returns | Status |
|---|---|---|---|
| `teamRoles` | — | `[TeamRole]` | **Deferred** — silver dependency |
| `roleRights` | — | `[RoleRight]` | ✅ Working (reads `user_rights_context`) |
| `teamAssociations` | — | `[TeamAssociation]` | ✅ Working (reads `user_backbone`) |
| `rolesWithPersonas` | — | `[RoleWithPersona]` | **Deferred** — silver dependency |
| `rightGroups` | — | `[RightGroup]` | ✅ Working (reads `right_groups`) |
| `rightsWithGroups` | — | `[RightWithGroup]` | ✅ Working (reads `user_rights_context`) |

### 7.7 Health

| Resolver | Args | Returns |
|---|---|---|
| `health` | — | `String` — DB connectivity check |

REST health endpoints also exposed for orchestration: `/health`, `/health/live`, `/health/ready`, `/config`.

---

## 8. Deferred work — silver tables

Two resolvers are intentionally not wired up because they depend on Databricks **silver graph tables** (`graph_vertices`, `graph_edges`) that haven't been synced to Lakebase yet:

| Resolver | Original Spark query relies on |
|---|---|
| `teamRoles` | `dbrix_m9e_scus.dev_silver.graph_vertices` + `graph_edges` with `props["Name"][0]` syntax |
| `rolesWithPersonas` | same |

Two approaches are under evaluation in the Databricks notebook (`GRAPH_DATA.md`, §9):

- **Approach A** — sync raw graph tables with `props` as JSON text, rewrite queries with Postgres JSONB operators.
- **Approach B** — pre-compute flat denormalised tables in Spark (`team_roles_flat`, `roles_with_personas_flat`), Postgres queries become trivial `SELECT *`.

Decision pending. Once made, the two resolvers and their `AllDataQueries` SQL templates will be re-enabled.

The wider service stands on its own without these — neither David's `/user/apps` ask nor the tenants-for-user ask depends on them.

---

## 9. Running locally

### One-time setup

```powershell
cd "C:\Users\YashSharma\Downloads\graphql-delta-api\.claude\worktrees\serene-knuth-3e9fc1"
pip install -r requirements.txt
```

### Set up `.env`

See §4. The role password lives in the worktree-local `.env` only — not committed.

### Smoke test the connection

```powershell
python -m lakebase_service.test_connection
```

Expected: connects, reports `current_user`, runs `COUNT(*)` against each Gold table, prints timings. (This script lives in `lakebase_service/` but exercises the same connection params as `app/`.)

### Run the service

```powershell
uvicorn app.main:app --reload --port 8000
```

### Playground

http://localhost:8000/graphql — Strawberry's built-in GraphiQL clone.

In the **Headers** panel:

```json
{ "X-Tenant-ID": "internal" }
```

Sample query:

```graphql
query {
  stats(table: "security") {
    totalGrants
    uniqueUsers
    uniqueCompanies
    uniqueTeams
    uniqueRoles
    uniqueRights
  }
}
```

### Health endpoints

| URL | Purpose |
|---|---|
| `/health` | Full check — opens a connection and queries. |
| `/health/live` | Liveness — process is running. |
| `/health/ready` | Readiness — DB connection succeeds. |
| `/config` | Echo current settings (host, schema, table names). |

---

## 10. Performance notes

### Verified numbers

From the smoke test against Lakebase:

| Operation | Laptop | In-region notebook |
|---|---|---|
| First connect (TLS + auth) | 3.0 s | 1.2 s |
| `SELECT 1` | 488 ms | — |
| `COUNT(*) company_security_overview` (15K) | 327 ms | 75 ms |
| `COUNT(*) rights_matrix` (5.4K) | 267 ms | 26 ms |
| `COUNT(*) user_backbone` (1.2K) | 257 ms | 16 ms |
| `COUNT(*) user_rights_context` (201K) | 516 ms | 269 ms |
| `COUNT(*) right_groups` (27) | 248 ms | 12 ms |

Conclusion: queries are **network-bound from the laptop** (~245 ms floor). Once the service runs in the same Azure region as Lakebase, response times drop to tens of ms for typical resolvers.

### Sources of latency in production

1. **Cross-region traffic** — eliminated if the service is deployed to South Central US.
2. **Cold pool** — pays the ~1.2 s handshake on first request after an idle period. The ping mechanism trades correctness for one slow request when this happens.
3. **`user_rights_context` scans** — its 201K rows mean any unbounded query against it is expensive. Most resolvers `LIMIT 1000` by default; respect that.

---

## 11. Open items / next steps

Tracked here so nothing is forgotten across context switches.

### Functional
- **`/user/apps` REST endpoint** — David's highest-priority ask. Definition of "app" still open (RightGroup? URL prefix? something else?). See chat history 2026-05-08.
- **`userTenants` resolver** — given a user email, list the tenants they belong to. Needs to flip the hardcoded `TENANT_REGISTRY` lookup. Multi-tenant case needs verification (`SELECT user_id, COUNT(DISTINCT company_id) FROM user_backbone GROUP BY user_id HAVING COUNT > 1`).
- **REST surface for DAPR gateway** — most likely we'll add REST endpoints alongside GraphQL so `Modutecture.API`'s `DaprInvokeClient` can call `controller/method`. Confirm with David before designing.

### Bugs to fix
- **`RightsMatrixQueries.matrix_wide`** uses backtick aliases (MySQL/Spark syntax); Postgres needs double quotes. Single `replace_all` fix.
- **f-string interpolation in queries** — `team_ref`/`user_ref`/`right_url`/`company_ref` are interpolated raw into SQL via f-strings. Currently safe because external callers can't reach the service directly (gateway is the only entry), but should be migrated to parameterised queries before any direct exposure.

### Deferred (silver tables)
- Sync `graph_vertices` + `graph_edges` to Lakebase (Approach A or B — decision pending).
- Re-enable `team_roles` and `roles_with_personas` resolvers.
- Restore `graph_vertices_table` / `graph_edges_table` properties in `app/config.py`.

### Infrastructure
- **Tenant registry** — replace hardcoded `TENANT_REGISTRY` with a real lookup (Delta table, Lakebase table, or secret store).
- **Production deploy** — Azure Container Apps in South Central US (or Databricks Apps once GA), co-located with Lakebase to eliminate network floor.
- **CORS** — currently `allow_origins=["*"]`. Restrict before any non-dev deploy.
- **Secrets** — `.env` is local dev only. Production secrets via Azure Key Vault (`azure-keyvault-secrets` is already in `requirements.txt`).
- **Auth on the gateway** — bearer token flow not yet implemented; token currently copied manually from web UI dev tab. David is wiring this up separately.

### Operational
- **Incremental sync** — current `mode="overwrite"` is fine at this scale; revisit if Gold tables grow significantly or refresh frequency increases.
- **Connection-pool tuning** — `minconn=1, maxconn=10` is conservative. Revisit under load.

---

## 12. References

- [`README.md`](README.md) — original service overview (pre-Lakebase, partially outdated)
- [`GRAPH_DATA.md`](GRAPH_DATA.md) — graph-data reference (silver tables work)
- [`QUERIES.md`](QUERIES.md) — example queries
- [`lakebase_service/`](lakebase_service/) — Day-1 lean prototype (not the runtime service; kept for smoke-testing)
