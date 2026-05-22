# graphql-lakebase

GraphQL service that exposes security, org-hierarchy, and rights data from a Lakebase Postgres instance. Internal to the Modutecture platform: clients reach it through the `Modutecture.API` gateway via DAPR service invocation, never directly. Built on FastAPI and Strawberry.

The data itself is produced by an external Spark notebook that walks a graph-shaped source dataset and lands silver and gold tables in Lakebase via JDBC. This service is read-mostly over those tables; a small mutation surface exists for creating vertices and edges that the next pipeline run picks up.

## Setup

Copy `.env.example` to `.env` and fill in Lakebase credentials.

```
LAKEBASE_HOST=<host>.database.<region>.azuredatabricks.net
LAKEBASE_PORT=5432
LAKEBASE_DB=databricks_postgres
LAKEBASE_USER=<role-name>
LAKEBASE_PASS=<password>
LAKEBASE_SCHEMA=public
```

Install dependencies into a virtualenv:

```
python -m venv .venv
.venv\Scripts\Activate.ps1
pip install -r requirements.txt
```

## Run

```
uvicorn "app.main:app" --reload --port 8000
```

Open http://localhost:8000/graphql. Every request needs an `X-Tenant-ID` header. Use `internal` for the internal tenant during local development.

## Endpoints

| Path | Purpose |
|---|---|
| `/graphql` | GraphQL playground and query endpoint |
| `/health` | Combined health with DB connectivity check |
| `/health/live` | Liveness probe (Aspire / k8s) |
| `/health/ready` | Readiness probe (verifies DB connection) |
| `/config` | Non-sensitive configuration dump |
| `/docs` | Swagger UI for the small REST surface |

## What this service exposes

- Security grants (`securityGrants`, `usersWithRight`) — Company > Team > User > Role > Right grant chain
- Rights matrix (`rightsMatrix`) — long and wide views of which user has which right URL
- User access summary (`userAccess`) — combined grants + rights for one user
- User backbone (`userBackbone`, `usersWithPersona`) — org hierarchy per user
- User rights context (`userRightsContext`) — fully denormalised User > Org > Role > Right > Category chain with multiple filters
- Lookups: `companies`, `teams`, `users`, `roles`, `rights`, `programs`, `projects`, `personas`, `categories`, `availableRightUrls`
- All-data queries (internal tenant only): `teamRoles`, `roleRights`, `teamAssociations`, `rolesWithPersonas`, `rightGroups`, `rightsWithGroups`
- Mutations: vertex creation (User, Team, Role, Persona, Program, Project, Company), edge assignment, vertex/edge deletion

See `QUERIES.md` for the full request-by-request reference.

## Tenant model

The `X-Tenant-ID` header drives tenant resolution. Tenants are defined in `app/auth/tenant.py` as a `TENANT_REGISTRY`; the resolver context injects a `TenantContext` that scopes every query. Some queries are restricted to the `internal` tenant via the `IsInternalTenant` permission class. See `SERVICE.md` for the full tenant model.

## Project structure

```
graphql-lakebase/
  app/
    main.py                       FastAPI entry point
    config.py                     Pydantic settings (reads .env)
    auth/
      tenant.py                   TENANT_REGISTRY, TenantContext, resolve_tenant
    database/
      connection.py               psycopg2 pool with idle-aware ping
      queries.py                  SQL templates for all queries
    graphql/
      schema.py                   Strawberry schema wiring
      types.py                    GraphQL type definitions (queries)
      mutation_types.py           GraphQL type definitions (mutations)
      resolvers.py                Query resolvers
      mutation_resolvers.py       Mutation resolvers
      permissions.py              IsAuthenticated, IsInternalTenant
  Dockerfile
  requirements.txt
  .env.example
  README.md
  QUERIES.md
  SERVICE.md
  GRAPH_DATA.md
```

## Data pipeline

An external Spark notebook produces the silver flat tables and gold tables this service reads. Tables are written to Lakebase Postgres `public` schema via JDBC. The notebook source is not part of this repo. See `GRAPH_DATA.md` for the table-level data model and column meanings.

## Deployment

### Docker

The included `Dockerfile` builds a slim runtime image, runs as a non-root user, and exposes port 8000.

```
docker build -t graphql-lakebase .
docker run --rm -p 8000:8000 --env-file .env graphql-lakebase
```

### Azure Container Apps

```
az containerapp create \
  --name graphql-lakebase \
  --resource-group <rg> \
  --environment <env> \
  --image <registry>/graphql-lakebase:<tag> \
  --target-port 8000 \
  --ingress internal
```

Use `internal` ingress: this service is not meant for direct public exposure.

## Security notes

- `LAKEBASE_PASS` is in `.env` for local development. For shared environments, source it from Key Vault or the platform's secret store, not a file in the image.
- CORS is permissive in development. Tighten the allow-list before any non-local deployment.
- SQL templates currently use f-string interpolation rather than parameterised queries. Acceptable while DAPR is the only entry point, but should migrate before any direct external exposure.
- The service trusts the `X-Tenant-ID` header; the gateway is expected to set it correctly. Do not expose this service without a trusted gateway in front.
