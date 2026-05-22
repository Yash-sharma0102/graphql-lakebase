# Graph Data Reference

A consolidated reference for the silver graph tables (`graph_vertices`, `graph_edges`) and what we know about their structure, contents, and downstream usage. This document is a working knowledge base — gaps are flagged with `???` and discovery queries are provided to fill them.

---

## 1. Source tables

| Table | Catalog path | Type |
|---|---|---|
| `graph_vertices` | `dbrix_m9e_scus.dev_silver.graph_vertices` | Delta |
| `graph_edges`    | `dbrix_m9e_scus.dev_silver.graph_edges`    | Delta |

These originate from a **Cosmos DB graph (Gremlin/TinkerPop) export**, which explains the property shape (every value is wrapped in an array, dates use `@type`/`@value` format).

### Postgres targets after sync

Two parallel approaches are being evaluated:

| Approach | Postgres tables | Rationale |
|---|---|---|
| **A. Raw graph (with JSON props)** | `public.graph_vertices`, `public.graph_edges` | Preserves all data; Postgres queries use `props::jsonb -> 'Name' ->> 0`. |
| **B. Pre-flattened joins**         | `public.team_roles_flat`, `public.roles_with_personas_flat` | All work happens in Spark; Postgres queries are flat `SELECT *`. |

---

## 2. Schema diagram (verified portions)

```
                      ┌───────────────┐
                      │   Persona     │
                      └───────┬───────┘
                              │
                              │ HasRole  (10 edges)
                              ▼
   ┌───────────────┐    ┌───────────────┐    ┌───────────────┐
   │     Team      │───▶│     Role      │    │     Right     │
   └───────┬───────┘    └───────────────┘    └───────────────┘
           │             HasRole (42)
           │
           │ HasTeam  (??? src, ??? dst)
           ▼
          ???

   ┌───────────────┐
   │     User      │  ◄── HasUser, HasUserRole, HasRight (counts and pairings ???)
   └───────────────┘

   ┌───────────────┐
   │   Project     │  ◄── HasProgram (??? pairings)
   └───────────────┘

   ┌───────────────┐
   │  RightGroup   │
   └───────────────┘
```

Solid arrows = verified. `???` = edge types we know exist but haven't yet mapped src/dst pairs for.

---

## 3. Vertex catalog

### Schema

```
graph_vertices
├── id     : string                       — unique vertex id
├── label  : string                       — type tag (Team, Role, Persona, …)
└── props  : map<string, array<...>>      — bag of properties, each value as array
```

### Known labels

| Label | `props` keys | Notes |
|---|---|---|
| **Right**      | `Name`, `Description`, `Uri`, `IsActive`, `IsDeleted`, `LastModifiedDate`, `partitionKey` | Names like `"View"`, `"Approve"`. `Uri` is a public-style URL (e.g. `https://rights.modutecture.com/category/view`). |
| **User**       | `UserName`, `FirstName`, (likely `LastName`, `Email`), `IsDeleted`, `LastModifiedDate` | `UserName` holds the email-style identifier (`bstarnes@modutecture.com`, `Sunil.J.Shah@kp.org`). |
| **RightGroup** | `Name?`, `Description`, `IsActive`, `IsDeleted`, `partitionKey` | (No sample names captured yet.) |
| **Project**    | `Name?`, `IsDeleted`, `LastModifiedDate`, `ScenarioId` | (No sample names captured yet.) |
| **Role**       | `Name` | Confirmed in flat output — see §5. |
| **Persona**    | `Name` | Confirmed in flat output — see §5. |
| **Team**       | `Name` | Confirmed in flat output — see §5. |

### `props` value conventions

Every value in `props` is wrapped in an array, even single-valued fields:

```json
{
  "Name":              ["Planner"],
  "Description":       [""],
  "IsActive":          ["True"],
  "IsDeleted":         ["False"],
  "Uri":               ["https://rights.modutecture.com/role/planner"],
  "partitionKey":      ["partitionKey"],
  "LastModifiedDate":  [{"@type": "g:Date", "@value": 1765493292380}]
}
```

**Important conventions:**
- Boolean-like fields (`IsActive`, `IsDeleted`) are stored as **strings** `"True"` / `"False"` — not real booleans.
- Date fields are TinkerPop typed-value objects: `@type: "g:Date"`, `@value: <Unix epoch in ms>`.
- Read pattern in Spark: `F.col("props")["Name"][0]`.
- Read pattern in Postgres (Approach A): `(props::jsonb -> 'Name' ->> 0)`.

---

## 4. Edge catalog

### Schema

```
graph_edges
├── edge_id : struct<relationId: string>    — unique edge id (Cosmos-style)
├── type    : string                        — edge type (HasRole, HasUser, …)
├── src     : string                        — source vertex id (joins graph_vertices.id)
├── dst     : string                        — destination vertex id
└── props   : map<string, array<...>>       — usually null; sometimes carries metadata
```

### Known edge types

| Edge type | Src label | Dst label | Count | `props` example | Verified |
|---|---|---|---|---|---|
| `HasRole`     | Team    | Role | 42  | mostly null | ✓ |
| `HasRole`     | Persona | Role | 10  | mostly null | ✓ |
| `HasUserRole` | ???     | ???  | ??? | `{"RoleId": ["69752"]}` | ✗ |
| `HasProgram`  | ???     | ???  | ??? | mostly null | ✗ |
| `HasTeam`     | ???     | ???  | ??? | ??? | ✗ |
| `HasUser`     | ???     | ???  | ??? | ??? | ✗ |
| `HasRight`    | ???     | ???  | ??? | ??? | ✗ |

### Notes on edges

- **`HasRole` is overloaded** — the same edge type covers two distinct relationships (Team→Role *and* Persona→Role). They are disambiguated by the labels of the joined vertices, not by an explicit subtype.
- **`HasUserRole` carries a `RoleId` in props** — this is redundant with `dst` and is likely a Cosmos→Gremlin conversion artefact.
- **`edge_id` is a struct** — `{"relationId": "12qj-pg8-cnp-3bc"}`. Will serialise to a JSON string in Postgres after flattening.

---

## 5. Known instances (samples)

Useful for sanity-checking joins and writing test queries.

### Roles

| ID       | Name                 |
|---------:|----------------------|
| 61656    | Document Controller  |
| 65712    | Configurator         |
| 69688    | SM Approver          |
| 69752    | Viewer               |
| 94408    | SM Editor            |
| 122952   | Author               |
| 127048   | Planner              |
| 131248   | Category             |
| 200776   | SM Owner             |

### Personas

| ID     | Name                              |
|-------:|-----------------------------------|
| 49336  | Administrator                     |
| 114760 | Assembler & Arranger of Content   |
| 118856 | Creator of Content                |

### Teams

| ID    | Name                    |
|------:|-------------------------|
| 32824 | Menifee                 |
| 36920 | MODULA Design           |
| 53448 | Clinic Module           |
| 69848 | Lloyd, Britta & Susie   |
| 78000 | MV BIM                  |
| 82040 | Folsom                  |

### Sample edges (from `team_roles_flat`)

| team_id | team_name      | role_id | role_name    |
|--------:|----------------|--------:|--------------|
| 53448   | Clinic Module  | 122952  | Author       |
| 53448   | Clinic Module  | 65712   | Configurator |
| 53448   | Clinic Module  | 127048  | Planner      |
| 53448   | Clinic Module  | 69752   | Viewer       |
| 82040   | Folsom         | 127048  | Planner      |
| 82040   | Folsom         | 69752   | Viewer       |

### Rights (excerpt of Uris)

- `https://rights.modutecture.com/category/view`
- `https://rights.modutecture.com/category/approve`
- (full enumeration pending)

---

## 6. Data quality observations

| Observation | Impact | Mitigation |
|---|---|---|
| Soft-deleted records (`IsDeleted: ["True"]`) are **included** in silver and not filtered by current flat-table builders. | Output may include stale roles/teams/personas. | Add `WHERE props["IsDeleted"][0] = "False"` in Spark before flattening — but match original Databricks `team_roles()` behaviour (no filter). |
| `HasRole` overloaded for Team→Role and Persona→Role. | A naive join on Role pulls both edge subtypes; LEFT JOIN can produce phantom rows in `roles_with_personas_flat`. | Filter the inner edge join to only `Persona→Role` edges before joining to Roles. (See §9.) |
| `props["Name"][0]` assumes Name array has exactly one element. | If a vertex ever has multiple Names, only the first is used silently. | Sufficient for current data; add validation if upstream changes. |
| `HasUserRole.props.RoleId` is redundant with `dst`. | Two sources of truth for the same fact. | Use `dst`; ignore `props.RoleId`. |
| Boolean-ish fields are strings (`"True"`/`"False"`). | Postgres can't filter with `= true`. | Compare as text or cast: `(props::jsonb ->> 'IsDeleted') = 'False'`. |
| Date fields are TinkerPop typed-value objects, not Unix timestamps directly. | `props["LastModifiedDate"][0]` returns a struct, not a number. | Drill in: `props["LastModifiedDate"][0]["@value"]` (Spark) or `(props::jsonb -> 'LastModifiedDate' -> 0 ->> '@value')::bigint` (Postgres). |

---

## 7. What we don't know yet

| Gap | Discovery query |
|---|---|
| Vertex count per label | `vertices_raw.groupBy("label").count()` |
| Edge count per type | `edges_raw.groupBy("type").count()` |
| Src/dst label pairs for **every** edge type | See §8 — full schema map. |
| Whether soft-deleted records are common | `vertices_raw.filter(F.col("props")["IsDeleted"][0] == "True").groupBy("label").count()` |
| Cardinality of `HasUserRole` per User | `edges_raw.filter(F.col("type") == "HasUserRole").groupBy("src").count()` |
| Whether all Team/Role/Persona vertices have a non-null `Name` | filter for null `props["Name"][0]` |

---

## 8. Discovery queries (Spark)

### 8.1. Full schema map — every (edge_type, src_label, dst_label)

Run this once to fill in §4 completely.

```python
schema_map = (
    edges_raw.alias("e")
        .join(vertices_raw.alias("s"), F.col("s.id") == F.col("e.src"))
        .join(vertices_raw.alias("d"), F.col("d.id") == F.col("e.dst"))
        .groupBy(
            F.col("e.type").alias("edge_type"),
            F.col("s.label").alias("src_label"),
            F.col("d.label").alias("dst_label"),
        )
        .count()
        .orderBy(F.desc("count"))
)
display(schema_map)
```

### 8.2. Vertex inventory

```python
display(vertices_raw.groupBy("label").count().orderBy(F.desc("count")))
```

### 8.3. Edge inventory

```python
display(edges_raw.groupBy("type").count().orderBy(F.desc("count")))
```

### 8.4. Soft-deleted vertices by label

```python
display(
    vertices_raw
        .filter(F.col("props")["IsDeleted"][0] == "True")
        .groupBy("label").count()
)
```

### 8.5. Roles/Personas/Teams without a Name

```python
for lbl in ["Role", "Persona", "Team"]:
    n = (
        vertices_raw
        .filter(F.col("label") == lbl)
        .filter(F.col("props")["Name"][0].isNull())
        .count()
    )
    print(f"{lbl} vertices missing Name: {n}")
```

---

## 9. Downstream queries (GraphQL service)

Two queries depend on this graph data. Both are currently broken in the worktree because they reference Spark-only syntax (`props['Name'][0]`) and tables that don't exist in Lakebase yet.

### 9.1. `team_roles` — every Team→Role pairing

**Approach A (raw graph, Postgres JSONB):**
```sql
SELECT
    e.src AS team_id,
    (t.props::jsonb -> 'Name' ->> 0) AS team_name,
    e.dst AS role_id,
    (r.props::jsonb -> 'Name' ->> 0) AS role_name
FROM public.graph_edges e
JOIN public.graph_vertices t ON t.id = e.src AND t.label = 'Team'
JOIN public.graph_vertices r ON r.id = e.dst AND r.label = 'Role'
WHERE e.type = 'HasRole'
ORDER BY team_name, role_name;
```

**Approach B (flat table):**
```sql
SELECT * FROM public.team_roles_flat;
```

### 9.2. `roles_with_personas` — every Role and (optionally) its Personas

**Critical:** the inner edge join must be pre-filtered to `Persona → Role` edges only — otherwise Team→Role edges create phantom rows with `persona = null`.

**Approach A:**
```sql
WITH persona_role_edges AS (
    SELECT e.src, e.dst
    FROM public.graph_edges e
    JOIN public.graph_vertices p ON p.id = e.src AND p.label = 'Persona'
    WHERE e.type = 'HasRole'
)
SELECT DISTINCT
    r.id AS role_id,
    (r.props::jsonb -> 'Name' ->> 0) AS role_name,
    p.id AS persona_id,
    (p.props::jsonb -> 'Name' ->> 0) AS persona_name
FROM public.graph_vertices r
LEFT JOIN persona_role_edges pre ON pre.dst = r.id
LEFT JOIN public.graph_vertices p ON p.id = pre.src AND p.label = 'Persona'
WHERE r.label = 'Role'
ORDER BY role_name, persona_name;
```

**Approach B:**
```sql
SELECT * FROM public.roles_with_personas_flat;
```

---

## 10. Migration notes (Delta → Postgres)

### What flattening changes

When syncing via JDBC with `to_json()` on complex types:

| Delta source | Postgres target | Read syntax |
|---|---|---|
| `props: map<string, array<string>>` | `props: text` (JSON-serialised) | `props::jsonb -> 'Key' ->> 0` |
| `edge_id: struct<relationId: string>` | `edge_id: text` | `edge_id::jsonb ->> 'relationId'` |
| `id`, `label`, `type`, `src`, `dst` (all strings) | `text` | direct |

### What is lost in Approach B

Pre-flattening throws away everything except `id` and `Name`:
- Description, Uri, IsActive, IsDeleted, LastModifiedDate, partitionKey — all dropped.
- If a future query needs these, the flat tables can't answer it.

### What is preserved in Approach A

All original `props` keys are preserved in the JSON-serialised `props` column; cast to `jsonb` at read time as needed.

### Indexing considerations (Approach A)

- `props` is `text`, so plain B-tree indexes on JSON keys aren't possible.
- Workaround: GIN expression index — e.g. `CREATE INDEX ON public.graph_vertices USING gin ((props::jsonb))`.
- Alternative: `ALTER COLUMN props TYPE jsonb USING props::jsonb` after sync (manual step; Spark JDBC writes `text`).

### Refresh strategy

Both approaches currently use `mode="overwrite"` — full table replacement. Acceptable for read-mostly reference data. If volume grows or refresh frequency increases, switch to incremental/CDC sync.

---

## 11. Glossary

| Term | Meaning |
|---|---|
| **TinkerPop / Gremlin** | Apache graph stack used by Cosmos DB Gremlin API. Source of the `props` shape and date format conventions. |
| **`@type` / `@value`** | TinkerPop's typed-value JSON encoding. `g:Date` means epoch milliseconds; other types include `g:Int64`, `g:UUID`. |
| **Approach A** | Sync raw graph tables to Postgres; query via JSONB casts. |
| **Approach B** | Pre-compute flat denormalised tables in Spark; Postgres queries become trivial selects. |
| **Soft delete** | `IsDeleted: ["True"]` on a vertex; record exists but is logically deleted. |
| **Overloaded edge** | A single `type` value (e.g. `HasRole`) used for multiple relationship semantics, distinguished by joined vertex labels. |
