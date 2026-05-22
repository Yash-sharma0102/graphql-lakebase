import strawberry
from strawberry.types import Info
from typing import List, Optional
import logging

from app.database import fetch_all, fetch_one
from app.database.queries import SecurityQueries, RightsMatrixQueries, BackboneQueries, UserRightsContextQueries, AllDataQueries
from app.graphql.types import (
    SecurityGrant, UserRightGrant,
    Company, Team, User, Role, Right,
    UserAccess, RightsMatrixResult, UserRightsRow, RightStatus, TableStats,
    Persona, Program, Project, UserBackbone, BackboneStats,
    Category, UserRightsContext, UserRightsContextStats,
    TeamRole, RoleRight, TeamAssociation, RoleWithPersona, RightGroup, RightWithGroup,
    row_to_security_grant, row_to_user_right_grant,
    row_to_company, row_to_team, row_to_user, row_to_role, row_to_right,
    row_to_user_backbone, row_to_program, row_to_project,
    row_to_user_rights_context, row_to_category,
    row_to_team_role, row_to_role_right, row_to_team_association,
    row_to_role_with_persona, row_to_right_group, row_to_right_with_group,
)
from app.graphql.permissions import IsAuthenticated, IsInternalTenant
from app.auth.tenant import TenantContext

logger = logging.getLogger(__name__)


def _tenant(info: Info) -> TenantContext:
    return info.context["tenant"]


@strawberry.type
class Query:

    @strawberry.field(
        description="Security grants with optional company/team/user filter",
        permission_classes=[IsAuthenticated],
    )
    def security_grants(
        self,
        info: Info,
        company_ref: Optional[str] = None,
        team_ref: Optional[str] = None,
        user_ref: Optional[str] = None,
        limit: int = 1000,
    ) -> List[SecurityGrant]:
        try:
            tenant = _tenant(info)
            effective_company = tenant.effective_company_ref(company_ref)

            if user_ref:
                query = SecurityQueries.by_user(user_ref, company_ref=effective_company)
            elif team_ref:
                query = SecurityQueries.by_team(team_ref, limit, company_ref=effective_company)
            elif effective_company:
                query = SecurityQueries.by_company(effective_company, limit)
            else:
                query = SecurityQueries.all_grants(limit)

            rows = fetch_all(query)
            return [row_to_security_grant(row) for row in rows]

        except Exception as e:
            logger.error(f"Error fetching security grants: {e}")
            raise

    @strawberry.field(
        description="Find users who hold a specific right URL",
        permission_classes=[IsAuthenticated],
    )
    def users_with_right(
        self,
        info: Info,
        right_url: str,
        limit: int = 1000,
    ) -> List[SecurityGrant]:
        try:
            tenant = _tenant(info)
            query = SecurityQueries.users_with_right(
                right_url, limit,
                company_ref=tenant.effective_company_ref(None),
            )
            rows = fetch_all(query)
            return [row_to_security_grant(row) for row in rows]
        except Exception as e:
            logger.error(f"Error fetching users with right: {e}")
            raise

    @strawberry.field(
        description="List all companies",
        permission_classes=[IsAuthenticated],
    )
    def companies(self, info: Info) -> List[Company]:
        try:
            tenant = _tenant(info)
            rows = fetch_all(SecurityQueries.unique_companies())
            companies = [row_to_company(row) for row in rows]
            if not tenant.is_internal and tenant.company_ref:
                ref = tenant.company_ref.lower()
                companies = [
                    c for c in companies
                    if (c.company_id or "").lower() == ref
                    or (c.company_name or "").lower() == ref
                ]
            return companies
        except Exception as e:
            logger.error(f"Error fetching companies: {e}")
            raise

    @strawberry.field(
        description="List teams, optionally filtered by companyId",
        permission_classes=[IsAuthenticated],
    )
    def teams(self, info: Info, company_id: Optional[str] = None) -> List[Team]:
        try:
            tenant = _tenant(info)
            effective_company = tenant.effective_company_ref(company_id)
            rows = fetch_all(SecurityQueries.unique_teams(effective_company))
            return [row_to_team(row) for row in rows]
        except Exception as e:
            logger.error(f"Error fetching teams: {e}")
            raise

    @strawberry.field(
        description="List users, optionally filtered by teamId",
        permission_classes=[IsAuthenticated],
    )
    def users(self, info: Info, team_id: Optional[str] = None, limit: int = 1000) -> List[User]:
        try:
            tenant = _tenant(info)
            rows = fetch_all(SecurityQueries.unique_users(
                team_id, limit,
                company_ref=tenant.effective_company_ref(None),
            ))
            return [row_to_user(row) for row in rows]
        except Exception as e:
            logger.error(f"Error fetching users: {e}")
            raise

    @strawberry.field(
        description="List all roles",
        permission_classes=[IsAuthenticated],
    )
    def roles(self, info: Info) -> List[Role]:
        try:
            rows = fetch_all(SecurityQueries.unique_roles())
            return [row_to_role(row) for row in rows]
        except Exception as e:
            logger.error(f"Error fetching roles: {e}")
            raise

    @strawberry.field(
        description="List all rights",
        permission_classes=[IsAuthenticated],
    )
    def rights(self, info: Info) -> List[Right]:
        try:
            rows = fetch_all(SecurityQueries.unique_rights())
            return [row_to_right(row) for row in rows]
        except Exception as e:
            logger.error(f"Error fetching rights: {e}")
            raise

    @strawberry.field(
        description="Rights matrix for given URLs, returns long + wide format",
        permission_classes=[IsAuthenticated],
    )
    def rights_matrix(
        self,
        info: Info,
        right_urls: List[str],
        user_email: Optional[str] = None,
        limit: int = 1000,
    ) -> RightsMatrixResult:
        try:
            tenant = _tenant(info)
            company_ref = tenant.effective_company_ref(None)

            if user_email:
                query = RightsMatrixQueries.by_user(user_email, company_ref=company_ref)
            else:
                query = RightsMatrixQueries.by_right_urls(right_urls, limit, company_ref=company_ref)

            rows = fetch_all(query)
            grants = [row_to_user_right_grant(row) for row in rows]

            user_rights_map = {}
            for grant in grants:
                key = grant.user_id
                if key not in user_rights_map:
                    user_rights_map[key] = {
                        "user_id": grant.user_id,
                        "email": grant.email,
                        "username": grant.username,
                        "full_name": grant.full_name,
                        "rights": {},
                    }
                user_rights_map[key]["rights"][grant.right_url] = grant.grant_scope

            matrix = []
            for user_data in user_rights_map.values():
                rights_status = [
                    RightStatus(
                        url=url,
                        granted=url in user_data["rights"],
                        grant_scope=user_data["rights"].get(url),
                    )
                    for url in right_urls
                ]
                matrix.append(UserRightsRow(
                    user_id=user_data["user_id"],
                    email=user_data["email"],
                    username=user_data["username"],
                    full_name=user_data["full_name"],
                    rights=rights_status,
                ))

            return RightsMatrixResult(
                grants=grants,
                matrix=matrix,
                right_urls=right_urls,
                total_users=len(matrix),
            )

        except Exception as e:
            logger.error(f"Error fetching rights matrix: {e}")
            raise

    @strawberry.field(
        description="All unique right URLs in the system",
        permission_classes=[IsAuthenticated],
    )
    def available_right_urls(self, info: Info) -> List[str]:
        try:
            tenant = _tenant(info)
            rows = fetch_all(RightsMatrixQueries.unique_right_urls(
                company_ref=tenant.effective_company_ref(None),
            ))
            return [row["right_url"] for row in rows if row.get("right_url")]
        except Exception as e:
            logger.error(f"Error fetching right URLs: {e}")
            raise

    @strawberry.field(
        description="Combined security grants + rights for a single user",
        permission_classes=[IsAuthenticated],
    )
    def user_access(self, info: Info, user_ref: str) -> Optional[UserAccess]:
        try:
            tenant = _tenant(info)
            company_ref = tenant.effective_company_ref(None)

            grants_rows = fetch_all(SecurityQueries.by_user(user_ref, company_ref=company_ref))
            grants = [row_to_security_grant(row) for row in grants_rows]

            if not grants:
                rights_rows = fetch_all(RightsMatrixQueries.by_user(user_ref))
                if not rights_rows:
                    return None

                first_row = rights_rows[0]
                user = User(
                    user_id=str(first_row.get("user_id")),
                    user_email=first_row.get("email"),
                    user_name=first_row.get("username"),
                    user_full_name=first_row.get("full_name"),
                )
                rights = [row_to_user_right_grant(row) for row in rights_rows]
                return UserAccess(user=user, grants=[], rights=rights)

            first_grant = grants[0]
            user = User(
                user_id=first_grant.user_id or "",
                user_email=first_grant.user_email,
                user_name=first_grant.user_name,
                user_full_name=first_grant.user_full_name,
            )

            rights_rows = fetch_all(RightsMatrixQueries.by_user(user_ref))
            rights = [row_to_user_right_grant(row) for row in rights_rows]

            return UserAccess(user=user, grants=grants, rights=rights)

        except Exception as e:
            logger.error(f"Error fetching user access: {e}")
            raise

    @strawberry.field(
        description="Table statistics (pass 'security' or 'rights')",
        permission_classes=[IsAuthenticated],
    )
    def stats(self, info: Info, table: str = "security") -> TableStats:
        try:
            tenant = _tenant(info)
            company_ref = tenant.effective_company_ref(None)

            if table == "rights":
                row = fetch_one(RightsMatrixQueries.table_stats(company_ref=company_ref))
                return TableStats(
                    total_grants=row.get("total_grants", 0),
                    unique_users=row.get("unique_users", 0),
                    unique_rights=row.get("unique_rights", 0),
                    last_refresh=str(row.get("last_refresh")) if row.get("last_refresh") else None,
                )
            else:
                row = fetch_one(SecurityQueries.table_stats())
                return TableStats(
                    total_grants=row.get("total_grants", 0),
                    unique_companies=row.get("unique_companies", 0),
                    unique_teams=row.get("unique_teams", 0),
                    unique_users=row.get("unique_users", 0),
                    unique_roles=row.get("unique_roles", 0),
                    unique_rights=row.get("unique_rights", 0),
                    last_refresh=str(row.get("last_refresh")) if row.get("last_refresh") else None,
                )
        except Exception as e:
            logger.error(f"Error fetching stats: {e}")
            raise

    @strawberry.field(description="Database connectivity check")
    def health(self) -> str:
        try:
            from app.database.connection import test_connection
            if test_connection():
                return "OK - Database connected"
            return "ERROR - Database connection failed"
        except Exception as e:
            return f"ERROR - {str(e)}"

    @strawberry.field(
        description="User backbone with org hierarchy. Filter by user/team/program/company/project.",
        permission_classes=[IsAuthenticated],
    )
    def user_backbone(
        self,
        info: Info,
        user_ref: Optional[str] = None,
        team_ref: Optional[str] = None,
        program_ref: Optional[str] = None,
        company_ref: Optional[str] = None,
        project_ref: Optional[str] = None,
        limit: int = 1000,
    ) -> List[UserBackbone]:
        try:
            tenant = _tenant(info)
            effective_company = tenant.effective_company_ref(company_ref)

            if user_ref:
                query = BackboneQueries.by_user(user_ref)
            elif team_ref:
                query = BackboneQueries.by_team(team_ref, limit)
            elif program_ref:
                query = BackboneQueries.by_program(program_ref, limit)
            elif effective_company:
                query = BackboneQueries.by_company(effective_company, limit)
            elif project_ref:
                query = BackboneQueries.by_project(project_ref, limit)
            else:
                query = BackboneQueries.all_users(limit)

            rows = fetch_all(query)
            return [row_to_user_backbone(row) for row in rows]

        except Exception as e:
            logger.error(f"Error fetching user backbone: {e}")
            raise

    @strawberry.field(
        description="Users matching a specific persona",
        permission_classes=[IsAuthenticated],
    )
    def users_with_persona(self, info: Info, persona_ref: str, limit: int = 1000) -> List[UserBackbone]:
        try:
            tenant = _tenant(info)
            rows = fetch_all(BackboneQueries.users_with_persona(
                persona_ref, limit,
                company_ref=tenant.effective_company_ref(None),
            ))
            return [row_to_user_backbone(row) for row in rows]
        except Exception as e:
            logger.error(f"Error fetching users with persona: {e}")
            raise

    @strawberry.field(
        description="List all programs",
        permission_classes=[IsAuthenticated],
    )
    def programs(self, info: Info) -> List[Program]:
        try:
            tenant = _tenant(info)
            rows = fetch_all(BackboneQueries.unique_programs(
                company_ref=tenant.effective_company_ref(None),
            ))
            return [row_to_program(row) for row in rows]
        except Exception as e:
            logger.error(f"Error fetching programs: {e}")
            raise

    @strawberry.field(
        description="List all projects",
        permission_classes=[IsAuthenticated],
    )
    def projects(self, info: Info) -> List[Project]:
        try:
            tenant = _tenant(info)
            rows = fetch_all(BackboneQueries.unique_projects(
                company_ref=tenant.effective_company_ref(None),
            ))
            return [row_to_project(row) for row in rows]
        except Exception as e:
            logger.error(f"Error fetching projects: {e}")
            raise

    @strawberry.field(
        description="List all personas",
        permission_classes=[IsAuthenticated],
    )
    def personas(self, info: Info) -> List[Persona]:
        try:
            tenant = _tenant(info)
            rows = fetch_all(BackboneQueries.unique_personas(
                company_ref=tenant.effective_company_ref(None),
            ))
            return [Persona(
                persona_id=str(row.get("persona_id")),
                persona_name=row.get("persona_name"),
            ) for row in rows]
        except Exception as e:
            logger.error(f"Error fetching personas: {e}")
            raise

    @strawberry.field(
        description="Backbone table statistics (internal only)",
        permission_classes=[IsAuthenticated, IsInternalTenant],
    )
    def backbone_stats(self, info: Info) -> BackboneStats:
        try:
            row = fetch_one(BackboneQueries.table_stats())
            return BackboneStats(
                total_rows=row.get("total_rows", 0),
                unique_users=row.get("unique_users", 0),
                unique_teams=row.get("unique_teams", 0),
                unique_programs=row.get("unique_programs", 0),
                unique_companies=row.get("unique_companies", 0),
                unique_projects=row.get("unique_projects", 0),
            )
        except Exception as e:
            logger.error(f"Error fetching backbone stats: {e}")
            raise

    @strawberry.field(
        description="Full user rights context with org hierarchy. Filter by user/team/company/role/right/category/program/project/accessType.",
        permission_classes=[IsAuthenticated],
    )
    def user_rights_context(
        self,
        info: Info,
        user_ref: Optional[str] = None,
        team_ref: Optional[str] = None,
        company_ref: Optional[str] = None,
        role_ref: Optional[str] = None,
        right_ref: Optional[str] = None,
        category_ref: Optional[str] = None,
        access_type: Optional[str] = None,
        program_ref: Optional[str] = None,
        project_ref: Optional[str] = None,
        limit: int = 1000,
    ) -> List[UserRightsContext]:
        try:
            tenant = _tenant(info)
            effective_company = tenant.effective_company_ref(company_ref)

            if user_ref:
                query = UserRightsContextQueries.by_user(user_ref)
            elif team_ref:
                query = UserRightsContextQueries.by_team(team_ref, limit)
            elif effective_company:
                query = UserRightsContextQueries.by_company(effective_company, limit)
            elif role_ref:
                query = UserRightsContextQueries.by_role(role_ref, limit)
            elif right_ref:
                query = UserRightsContextQueries.by_right(right_ref, limit)
            elif category_ref:
                query = UserRightsContextQueries.by_category(category_ref, limit)
            elif access_type:
                query = UserRightsContextQueries.by_access_type(access_type, limit)
            elif program_ref:
                query = UserRightsContextQueries.by_program(program_ref, limit)
            elif project_ref:
                query = UserRightsContextQueries.by_project(project_ref, limit)
            else:
                query = UserRightsContextQueries.all_rows(limit)

            rows = fetch_all(query)
            return [row_to_user_rights_context(row) for row in rows]

        except Exception as e:
            logger.error(f"Error fetching user rights context: {e}")
            raise

    @strawberry.field(
        description="List all right categories (right groups)",
        permission_classes=[IsAuthenticated],
    )
    def categories(self, info: Info) -> List[Category]:
        try:
            rows = fetch_all(UserRightsContextQueries.unique_categories())
            return [row_to_category(row) for row in rows]
        except Exception as e:
            logger.error(f"Error fetching categories: {e}")
            raise

    # -- All-data queries (internal only) --

    @strawberry.field(
        description="All team-to-role mappings (internal only)",
        permission_classes=[IsAuthenticated, IsInternalTenant],
    )
    def team_roles(self, info: Info) -> List[TeamRole]:
        try:
            rows = fetch_all(AllDataQueries.team_roles())
            return [row_to_team_role(row) for row in rows]
        except Exception as e:
            logger.error(f"Error fetching team roles: {e}")
            raise

    @strawberry.field(
        description="All role-to-right mappings (internal only)",
        permission_classes=[IsAuthenticated, IsInternalTenant],
    )
    def role_rights(self, info: Info) -> List[RoleRight]:
        try:
            rows = fetch_all(AllDataQueries.role_rights())
            return [row_to_role_right(row) for row in rows]
        except Exception as e:
            logger.error(f"Error fetching role rights: {e}")
            raise

    @strawberry.field(
        description="All team associations to company/program/project (internal only)",
        permission_classes=[IsAuthenticated, IsInternalTenant],
    )
    def team_associations(self, info: Info) -> List[TeamAssociation]:
        try:
            rows = fetch_all(AllDataQueries.team_associations())
            return [row_to_team_association(row) for row in rows]
        except Exception as e:
            logger.error(f"Error fetching team associations: {e}")
            raise

    @strawberry.field(
        description="All roles with their persona mapping (internal only)",
        permission_classes=[IsAuthenticated, IsInternalTenant],
    )
    def roles_with_personas(self, info: Info) -> List[RoleWithPersona]:
        try:
            rows = fetch_all(AllDataQueries.roles_with_personas())
            return [row_to_role_with_persona(row) for row in rows]
        except Exception as e:
            logger.error(f"Error fetching roles with personas: {e}")
            raise

    @strawberry.field(
        description="All right groups (categories) with parent/child hierarchy",
        permission_classes=[IsAuthenticated],
    )
    def right_groups(self, info: Info) -> List[RightGroup]:
        try:
            rows = fetch_all(AllDataQueries.right_groups())
            return [row_to_right_group(row) for row in rows]
        except Exception as e:
            logger.error(f"Error fetching right groups: {e}")
            raise

    @strawberry.field(
        description="All rights with their right group (category) assignment",
        permission_classes=[IsAuthenticated],
    )
    def rights_with_groups(self, info: Info) -> List[RightWithGroup]:
        try:
            rows = fetch_all(AllDataQueries.rights_with_groups())
            return [row_to_right_with_group(row) for row in rows]
        except Exception as e:
            logger.error(f"Error fetching rights with groups: {e}")
            raise

    @strawberry.field(
        description="User rights context table statistics (internal only)",
        permission_classes=[IsAuthenticated, IsInternalTenant],
    )
    def user_rights_context_stats(self, info: Info) -> UserRightsContextStats:
        try:
            row = fetch_one(UserRightsContextQueries.table_stats())
            return UserRightsContextStats(
                total_rows=row.get("total_rows", 0),
                unique_users=row.get("unique_users", 0),
                unique_companies=row.get("unique_companies", 0),
                unique_programs=row.get("unique_programs", 0),
                unique_projects=row.get("unique_projects", 0),
                unique_teams=row.get("unique_teams", 0),
                unique_roles=row.get("unique_roles", 0),
                unique_rights=row.get("unique_rights", 0),
                unique_categories=row.get("unique_categories", 0),
                last_refresh=str(row.get("last_refresh")) if row.get("last_refresh") else None,
            )
        except Exception as e:
            logger.error(f"Error fetching user rights context stats: {e}")
            raise
