# GraphQL Queries Reference

All queries run at `http://localhost:8000/graphql`.

Every request must include an `X-Tenant-ID` header. Use `internal` for the internal tenant during local development. Queries marked "internal only" reject other tenants via the `IsInternalTenant` permission class.

---

## Health & Stats

### Health Check
```graphql
{ health }
```

### Security Table Stats
```graphql
{
  stats(table: "security") {
    totalGrants
    uniqueCompanies
    uniqueTeams
    uniqueUsers
    uniqueRoles
    uniqueRights
    lastRefresh
  }
}
```

### Rights Table Stats
```graphql
{
  stats(table: "rights") {
    totalGrants
    uniqueUsers
    uniqueRights
  }
}
```

### Backbone Table Stats
```graphql
{
  backboneStats {
    totalRows
    uniqueUsers
    uniqueTeams
    uniquePrograms
    uniqueCompanies
    uniqueProjects
  }
}
```

---

## Entity Lists

### Companies
```graphql
{ companies { companyId companyName } }
```

### Teams (all)
```graphql
{ teams { teamId teamName companyId companyName } }
```

### Teams (filtered by company)
```graphql
{ teams(companyId: "4344") { teamId teamName companyName } }
```

### Users (all, with limit)
```graphql
{ users(limit: 20) { userId userEmail userName userFullName } }
```

### Users (filtered by team)
```graphql
{ users(teamId: "41192", limit: 10) { userId userEmail userFullName } }
```

### Roles
```graphql
{ roles { roleId roleName } }
```

### Rights
```graphql
{ rights { rightId rightUrl rightName } }
```

### Programs
```graphql
{ programs { programId programName } }
```

### Projects
```graphql
{ projects { projectId projectName } }
```

### Personas
```graphql
{ personas { personaId personaName } }
```

### Available Right URLs
```graphql
{ availableRightUrls }
```

---

## Security Grants

### All grants
```graphql
{
  securityGrants(limit: 50) {
    companyName teamName userEmail userName
    roleName rightUrl rightName grantPath
  }
}
```

### Filter by company (ID or name)
```graphql
{
  securityGrants(companyRef: "Kaiser Permanente", limit: 20) {
    companyName teamName userEmail roleName rightUrl
  }
}
```

### Filter by team (ID or name)
```graphql
{
  securityGrants(teamRef: "Folsom", limit: 20) {
    companyName teamName userEmail roleName rightUrl
  }
}
```

### Filter by user (ID, email, or username)
```graphql
{
  securityGrants(userRef: "reyes.santos@mv-bim.com") {
    companyName teamName roleName rightUrl grantPath
  }
}
```

> Filter priority: userRef > teamRef > companyRef. If multiple are passed, only the highest priority one applies.

### Users with a specific right
```graphql
{
  usersWithRight(rightUrl: "https://rights.modutecture.com/library/view", limit: 20) {
    userEmail userFullName teamName roleName grantPath
  }
}
```

---

## User Access (Combined View)

Returns security grants + rights matrix data for a single user.

```graphql
{
  userAccess(userRef: "reyes.santos@mv-bim.com") {
    user { userId userEmail userFullName }
    totalGrants
    uniqueTeams
    uniqueRights
    grants { teamName roleName rightUrl }
    rights { rightUrl grantScope }
  }
}
```

Returns `null` if the user is not found in either table.

---

## Rights Matrix

### By right URLs (long + wide format)
```graphql
{
  rightsMatrix(rightUrls: [
    "https://rights.modutecture.com/library/view",
    "https://rights.modutecture.com/catalog/view"
  ], limit: 20) {
    totalUsers
    rightUrls
    grants { email fullName rightUrl grantScope }
    matrix {
      email fullName
      rights { url granted grantScope }
    }
  }
}
```

### Filtered by user email
```graphql
{
  rightsMatrix(
    rightUrls: ["https://rights.modutecture.com/library/view"],
    userEmail: "reyes.santos@mv-bim.com"
  ) {
    totalUsers
    grants { rightUrl grantScope }
    matrix { rights { url granted grantScope } }
  }
}
```

---

## Backbone (Org Hierarchy)

### All users
```graphql
{
  userBackbone(limit: 10) {
    userId userName teamName programName companyName projectName
    personas { personaId personaName }
  }
}
```

### Filter by user
```graphql
{
  userBackbone(userRef: "reyes.santos@mv-bim.com") {
    userName teamName programName companyName projectName
    personas { personaName }
  }
}
```

### Filter by team
```graphql
{
  userBackbone(teamRef: "Folsom", limit: 10) {
    userName teamName programName companyName
  }
}
```

### Filter by program
```graphql
{
  userBackbone(programRef: "PMOB", limit: 10) {
    userName teamName programName companyName
  }
}
```

### Filter by company
```graphql
{
  userBackbone(companyRef: "Kaiser Permanente", limit: 10) {
    userName teamName programName companyName
  }
}
```

### Filter by project
```graphql
{
  userBackbone(projectRef: "some-project", limit: 10) {
    userName teamName projectName companyName
  }
}
```

> Filter priority: userRef > teamRef > programRef > companyRef > projectRef.

### Users with a specific persona
```graphql
{
  usersWithPersona(personaRef: "Consumer of Content", limit: 10) {
    userName teamName companyName
    personas { personaName }
  }
}
```

Can also filter by persona ID instead of name.

---

## User Rights Context (Full Chain)

Queries the `user_rights_context` gold table: User > Company > Program > Project > Team > Role > Right > Category, with access type (Via Team / Direct).

### All rows
```graphql
{
  userRightsContext(limit: 20) {
    userId userName userEmail
    companyName programName projectName teamName
    roleName accessType
    rightUrl rightName
    categoryName
  }
}
```

### Filter by user (ID, email, or name)
```graphql
{
  userRightsContext(userRef: "user@email.com") {
    companyName teamName roleName accessType
    rightUrl rightName categoryName
  }
}
```

### Filter by team (ID or name)
```graphql
{
  userRightsContext(teamRef: "Folsom", limit: 50) {
    userName userEmail roleName accessType rightUrl categoryName
  }
}
```

### Filter by company (ID or name)
```graphql
{
  userRightsContext(companyRef: "Kaiser Permanente", limit: 50) {
    userName teamName roleName accessType rightUrl categoryName
  }
}
```

### Filter by role (ID or name)
```graphql
{
  userRightsContext(roleRef: "SomeRole", limit: 50) {
    userName teamName accessType rightUrl rightName categoryName
  }
}
```

### Filter by right (ID, URL, or name)
```graphql
{
  userRightsContext(rightRef: "https://rights.modutecture.com/library/view", limit: 50) {
    userName teamName roleName accessType categoryName
  }
}
```

### Filter by category / right group (ID or name)
```graphql
{
  userRightsContext(categoryRef: "SomeCategory", limit: 50) {
    userName rightUrl rightName accessType
  }
}
```

### Filter by access type ("Via Team" or "Direct")
```graphql
{
  userRightsContext(accessType: "Direct", limit: 50) {
    userName teamName roleName rightUrl categoryName
  }
}
```

### Filter by program (ID or name)
```graphql
{
  userRightsContext(programRef: "PMOB", limit: 50) {
    userName teamName roleName rightUrl categoryName
  }
}
```

### Filter by project (ID or name)
```graphql
{
  userRightsContext(projectRef: "some-project", limit: 50) {
    userName teamName roleName rightUrl categoryName
  }
}
```

> Filter priority: userRef > teamRef > companyRef > roleRef > rightRef > categoryRef > accessType > programRef > projectRef.

### List all categories (right groups)
```graphql
{ categories { categoryId categoryName } }
```

### User Rights Context Stats
```graphql
{
  userRightsContextStats {
    totalRows uniqueUsers uniqueCompanies uniquePrograms
    uniqueProjects uniqueTeams uniqueRoles uniqueRights
    uniqueCategories lastRefresh
  }
}
```

---

## All-Data Queries (internal only)

These return full unfiltered listings from the silver flat tables. They require `X-Tenant-ID: internal`.

### Team to role mapping
```graphql
{ teamRoles { companyName teamId teamName roleId roleName teamIsDeleted roleIsDeleted } }
```

### Role to right mapping
```graphql
{ roleRights { companyName roleName rightId rightName rightUrl roleIsDeleted rightIsDeleted } }
```

### Team associations to parent (Company / Program / Project)
```graphql
{ teamAssociations { companyName parentLabel parentName teamId teamName } }
```

### Roles with their personas
```graphql
{ rolesWithPersonas { companyName roleName personaName personaIsDeleted } }
```

### Right groups (categories) with parent hierarchy
```graphql
{ rightGroups { rightGroupId rightGroupName parentId companyName } }
```

### Rights with their right group (category) assignment
```graphql
{ rightsWithGroups { rightId rightUrl rightName rightGroupId rightGroupName } }
```

---

## Mutations

### Create Vertices

| Mutation | Required Args | Optional Args | Returns |
|---|---|---|---|
| `createUser` | `userName` | `email`, `displayName`, `userId` | `UserCreated` |
| `createTeam` | `teamName` | `teamId` | `TeamCreated` |
| `createRole` | `roleName` | `roleId` | `RoleCreated` |
| `createPersona` | `personaName` | `personaId` | `PersonaCreated` |
| `createProgram` | `programName` | `programId` | `ProgramCreated` |
| `createProject` | `projectName` | `projectId` | `ProjectCreated` |
| `createCompany` | `companyName` | `companyId` | `CompanyCreated` |

### Create Edges (Assignments)

| Mutation | Args | Edge Direction |
|---|---|---|
| `assignUserToTeam` | `teamId`, `userId` | Team -HasUserRole-> User |
| `assignRoleToUser` | `roleId`, `userId` | Role -HasUser-> User |
| `assignRoleToTeam` | `teamId`, `roleId` | Team -HasRole-> Role |
| `assignPersonaToRole` | `personaId`, `roleId` | Persona -HasRole-> Role |
| `assignTeamToProject` | `projectId`, `teamId` | Project -HasTeam-> Team |
| `assignProgramToTeam` | `programId`, `teamId` | Program -HasProgram-> Team |
| `assignCompanyToProgram` | `programId`, `companyId` | Program -HasCompany-> Company |

### Delete

| Mutation | Args | Description |
|---|---|---|
| `deleteVertex` | `vertexId` | Deletes vertex and all connected edges |
| `deleteEdge` | `src`, `dst`, `edgeType` | Deletes a specific edge |

All mutation responses include `success` (Boolean) and `message` (String).

---

## REST Endpoints

| Endpoint | Description |
|---|---|
| `GET /` | API info |
| `GET /health` | Health check with DB status |
| `GET /health/live` | Liveness probe (for Aspire) |
| `GET /health/ready` | Readiness probe (checks DB) |
| `GET /config` | Non-sensitive configuration |
| `GET /docs` | Swagger UI |
| `GET /graphql` | GraphQL playground |

---

## Known Gaps

The following mutations are not yet implemented. Track here so callers know to expect them later rather than searching the schema.

| Missing mutation | Purpose |
|---|---|
| `createRight` | Create a new Right vertex (with `rightName`, `rightUrl`). |
| `assignRightToRole` | Create a `Role -HasRight-> Right` edge. |
| `createRightGroup` | Create a new RightGroup (category) vertex. |
| `assignRightToRightGroup` | Create a `RightGroup -HasRight-> Right` edge so the right shows up under a category in `userRightsContext`. |
| `assignRightGroupToRightGroup` | Create a `RightGroup -HasRightGroup-> RightGroup` edge (category hierarchy). |

Until these land, new rights can only be inserted by editing the source graph dataset upstream of the pipeline.
