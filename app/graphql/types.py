import strawberry
from typing import List, Optional
from enum import Enum
from datetime import datetime


@strawberry.enum
class GrantPath(Enum):
    TEAM_USER_ROLE = "Team_UserRole"
    ROLE_HAS_USER = "Role_HasUser"


@strawberry.enum
class GrantScope(Enum):
    ROLE = "Role"
    TEAM = "Team"


@strawberry.type
class Company:
    company_id: str
    company_name: Optional[str] = None


@strawberry.type
class Team:
    team_id: str
    team_name: Optional[str] = None
    company_id: Optional[str] = None
    company_name: Optional[str] = None


@strawberry.type
class User:
    user_id: str
    user_email: Optional[str] = None
    user_name: Optional[str] = None
    user_full_name: Optional[str] = None


@strawberry.type
class Role:
    role_id: str
    role_name: Optional[str] = None


@strawberry.type
class Right:
    right_id: str
    right_url: Optional[str] = None
    right_name: Optional[str] = None


@strawberry.type(description="Company > Team > User > Role > Right grant chain")
class SecurityGrant:
    company_id: Optional[str] = strawberry.field(default=None)
    company_name: Optional[str] = strawberry.field(default=None)
    team_id: Optional[str] = strawberry.field(default=None)
    team_name: Optional[str] = strawberry.field(default=None)
    user_id: Optional[str] = strawberry.field(default=None)
    user_email: Optional[str] = strawberry.field(default=None)
    user_name: Optional[str] = strawberry.field(default=None)
    user_full_name: Optional[str] = strawberry.field(default=None)
    role_id: Optional[str] = strawberry.field(default=None)
    role_name: Optional[str] = strawberry.field(default=None)
    right_id: Optional[str] = strawberry.field(default=None)
    right_url: Optional[str] = strawberry.field(default=None)
    right_name: Optional[str] = strawberry.field(default=None)
    grant_path: Optional[str] = strawberry.field(default=None)


@strawberry.type
class UserRightGrant:
    user_id: str
    email: Optional[str] = None
    username: Optional[str] = None
    full_name: Optional[str] = None
    right_url: str
    grant_scope: Optional[str] = None


@strawberry.type
class UserAccess:
    user: User
    grants: List[SecurityGrant]
    rights: List[UserRightGrant]

    @strawberry.field
    def total_grants(self) -> int:
        return len(self.grants)

    @strawberry.field
    def unique_teams(self) -> List[str]:
        return list(set(g.team_name for g in self.grants if g.team_name))

    @strawberry.field
    def unique_rights(self) -> List[str]:
        return list(set(r.right_url for r in self.rights if r.right_url))


@strawberry.type
class RightStatus:
    url: str
    granted: bool
    grant_scope: Optional[str] = None


@strawberry.type
class UserRightsRow:
    user_id: str
    email: Optional[str] = None
    username: Optional[str] = None
    full_name: Optional[str] = None
    rights: List[RightStatus]


@strawberry.type
class RightsMatrixResult:
    grants: List[UserRightGrant]
    matrix: List[UserRightsRow]
    right_urls: List[str]
    total_users: int


@strawberry.type
class TableStats:
    total_grants: int
    unique_companies: Optional[int] = None
    unique_teams: Optional[int] = None
    unique_users: int
    unique_roles: Optional[int] = None
    unique_rights: int
    last_refresh: Optional[str] = None


def row_to_security_grant(row: dict) -> SecurityGrant:
    return SecurityGrant(
        company_id=str(row.get("company_id")) if row.get("company_id") else None,
        company_name=row.get("company_name"),
        team_id=str(row.get("team_id")) if row.get("team_id") else None,
        team_name=row.get("team_name"),
        user_id=str(row.get("user_id")) if row.get("user_id") else None,
        user_email=row.get("user_email"),
        user_name=row.get("user_name"),
        user_full_name=row.get("user_full_name"),
        role_id=str(row.get("role_id")) if row.get("role_id") else None,
        role_name=row.get("role_name"),
        right_id=str(row.get("right_id")) if row.get("right_id") else None,
        right_url=row.get("right_url"),
        right_name=row.get("right_name"),
        grant_path=row.get("grant_path"),
    )


def row_to_user_right_grant(row: dict) -> UserRightGrant:
    return UserRightGrant(
        user_id=str(row.get("user_id")),
        email=row.get("email"),
        username=row.get("username"),
        full_name=row.get("full_name"),
        right_url=row.get("right_url", ""),
        grant_scope=row.get("grant_scope"),
    )


def row_to_company(row: dict) -> Company:
    return Company(
        company_id=str(row.get("company_id")),
        company_name=row.get("company_name"),
    )


def row_to_team(row: dict) -> Team:
    return Team(
        team_id=str(row.get("team_id")),
        team_name=row.get("team_name"),
        company_id=str(row.get("company_id")) if row.get("company_id") else None,
        company_name=row.get("company_name"),
    )


def row_to_user(row: dict) -> User:
    return User(
        user_id=str(row.get("user_id")),
        user_email=row.get("user_email"),
        user_name=row.get("user_name"),
        user_full_name=row.get("user_full_name"),
    )


def row_to_role(row: dict) -> Role:
    return Role(
        role_id=str(row.get("role_id")),
        role_name=row.get("role_name"),
    )


def row_to_right(row: dict) -> Right:
    return Right(
        right_id=str(row.get("right_id")),
        right_url=row.get("right_url"),
        right_name=row.get("right_name"),
    )


@strawberry.type(description="Team-to-Role mapping (all data, no user filter)")
class TeamRole:
    team_id: str
    team_name: Optional[str] = None
    role_id: str
    role_name: Optional[str] = None


@strawberry.type(description="Role-to-Right mapping (all data, no user filter)")
class RoleRight:
    role_id: str
    role_name: Optional[str] = None
    right_id: str
    right_name: Optional[str] = None
    right_url: Optional[str] = None


@strawberry.type(description="Team association to company/program/project (all data, no user filter)")
class TeamAssociation:
    team_id: str
    team_name: Optional[str] = None
    company_id: Optional[str] = None
    company_name: Optional[str] = None
    program_id: Optional[str] = None
    program_name: Optional[str] = None
    project_id: Optional[str] = None
    project_name: Optional[str] = None


@strawberry.type(description="Role with persona mapping (all data)")
class RoleWithPersona:
    role_id: str
    role_name: Optional[str] = None
    persona_id: Optional[str] = None
    persona_name: Optional[str] = None


@strawberry.type(description="Right group (category) with parent hierarchy")
class RightGroup:
    right_group_id: str
    right_group_name: Optional[str] = None
    parent_id: Optional[str] = None


@strawberry.type(description="Right with its right group (category) assignment")
class RightWithGroup:
    right_id: str
    right_name: Optional[str] = None
    right_url: Optional[str] = None
    right_group_id: Optional[str] = None
    right_group_name: Optional[str] = None


def row_to_team_role(row: dict) -> TeamRole:
    return TeamRole(
        team_id=str(row.get("team_id")),
        team_name=row.get("team_name"),
        role_id=str(row.get("role_id")),
        role_name=row.get("role_name"),
    )


def row_to_role_right(row: dict) -> RoleRight:
    return RoleRight(
        role_id=str(row.get("role_id")),
        role_name=row.get("role_name"),
        right_id=str(row.get("right_id")),
        right_name=row.get("right_name"),
        right_url=row.get("right_url"),
    )


def row_to_team_association(row: dict) -> TeamAssociation:
    return TeamAssociation(
        team_id=str(row.get("team_id")),
        team_name=row.get("team_name"),
        company_id=str(row.get("company_id")) if row.get("company_id") else None,
        company_name=row.get("company_name"),
        program_id=str(row.get("program_id")) if row.get("program_id") else None,
        program_name=row.get("program_name"),
        project_id=str(row.get("project_id")) if row.get("project_id") else None,
        project_name=row.get("project_name"),
    )


def row_to_role_with_persona(row: dict) -> RoleWithPersona:
    return RoleWithPersona(
        role_id=str(row.get("role_id")),
        role_name=row.get("role_name"),
        persona_id=str(row.get("persona_id")) if row.get("persona_id") else None,
        persona_name=row.get("persona_name"),
    )


def row_to_right_group(row: dict) -> RightGroup:
    return RightGroup(
        right_group_id=str(row.get("right_group_id")),
        right_group_name=row.get("right_group_name"),
        parent_id=str(row.get("parent_id")) if row.get("parent_id") else None,
    )


def row_to_right_with_group(row: dict) -> RightWithGroup:
    return RightWithGroup(
        right_id=str(row.get("right_id")),
        right_name=row.get("right_name"),
        right_url=row.get("right_url"),
        right_group_id=str(row.get("right_group_id")) if row.get("right_group_id") else None,
        right_group_name=row.get("right_group_name"),
    )


@strawberry.type
class Persona:
    persona_id: str
    persona_name: Optional[str] = None


@strawberry.type
class Program:
    program_id: str
    program_name: Optional[str] = None


@strawberry.type
class Project:
    project_id: str
    project_name: Optional[str] = None


@strawberry.type
class UserBackbone:
    user_id: str
    user_name: Optional[str] = None
    team_id: Optional[str] = None
    team_name: Optional[str] = None
    program_id: Optional[str] = None
    program_name: Optional[str] = None
    company_id: Optional[str] = None
    company_name: Optional[str] = None
    project_id: Optional[str] = None
    project_name: Optional[str] = None
    personas: Optional[List[Persona]] = None


@strawberry.type
class BackboneStats:
    total_rows: int
    unique_users: int
    unique_teams: int
    unique_programs: int
    unique_companies: int
    unique_projects: int


def row_to_persona(p: dict) -> Persona:
    return Persona(
        persona_id=str(p.get("persona_id", "")),
        persona_name=p.get("persona_name"),
    )


def row_to_program(row: dict) -> Program:
    return Program(
        program_id=str(row.get("program_id")),
        program_name=row.get("program_name"),
    )


def row_to_project(row: dict) -> Project:
    return Project(
        project_id=str(row.get("project_id")),
        project_name=row.get("project_name"),
    )


@strawberry.type
class Category:
    category_id: str
    category_name: Optional[str] = None


@strawberry.type(description="Full user rights context: user > org hierarchy > role > right > category")
class UserRightsContext:
    user_id: Optional[str] = strawberry.field(default=None)
    user_name: Optional[str] = strawberry.field(default=None)
    user_email: Optional[str] = strawberry.field(default=None)
    company_id: Optional[str] = strawberry.field(default=None)
    company_name: Optional[str] = strawberry.field(default=None)
    program_id: Optional[str] = strawberry.field(default=None)
    program_name: Optional[str] = strawberry.field(default=None)
    project_id: Optional[str] = strawberry.field(default=None)
    project_name: Optional[str] = strawberry.field(default=None)
    team_id: Optional[str] = strawberry.field(default=None)
    team_name: Optional[str] = strawberry.field(default=None)
    role_id: Optional[str] = strawberry.field(default=None)
    role_name: Optional[str] = strawberry.field(default=None)
    access_type: Optional[str] = strawberry.field(default=None)
    right_id: Optional[str] = strawberry.field(default=None)
    right_url: Optional[str] = strawberry.field(default=None)
    right_name: Optional[str] = strawberry.field(default=None)
    category_id: Optional[str] = strawberry.field(default=None)
    category_name: Optional[str] = strawberry.field(default=None)


@strawberry.type
class UserRightsContextStats:
    total_rows: int
    unique_users: int
    unique_companies: int
    unique_programs: int
    unique_projects: int
    unique_teams: int
    unique_roles: int
    unique_rights: int
    unique_categories: int
    last_refresh: Optional[str] = None


def row_to_user_rights_context(row: dict) -> UserRightsContext:
    return UserRightsContext(
        user_id=str(row.get("user_id")) if row.get("user_id") else None,
        user_name=row.get("user_name"),
        user_email=row.get("user_email"),
        company_id=str(row.get("company_id")) if row.get("company_id") else None,
        company_name=row.get("company_name"),
        program_id=str(row.get("program_id")) if row.get("program_id") else None,
        program_name=row.get("program_name"),
        project_id=str(row.get("project_id")) if row.get("project_id") else None,
        project_name=row.get("project_name"),
        team_id=str(row.get("team_id")) if row.get("team_id") else None,
        team_name=row.get("team_name"),
        role_id=str(row.get("role_id")) if row.get("role_id") else None,
        role_name=row.get("role_name"),
        access_type=row.get("access_type"),
        right_id=str(row.get("right_id")) if row.get("right_id") else None,
        right_url=row.get("right_url"),
        right_name=row.get("right_name"),
        category_id=str(row.get("category_id")) if row.get("category_id") else None,
        category_name=row.get("category_name"),
    )


def row_to_category(row: dict) -> Category:
    return Category(
        category_id=str(row.get("category_id")),
        category_name=row.get("category_name"),
    )


def row_to_user_backbone(row: dict) -> UserBackbone:
    personas_raw = row.get("personas")
    personas = None

    try:
        if personas_raw is not None:
            if isinstance(personas_raw, list) and len(personas_raw) > 0:
                personas = [row_to_persona(p) for p in personas_raw]
            elif isinstance(personas_raw, str) and personas_raw.strip():
                import json
                try:
                    personas_list = json.loads(personas_raw)
                    if isinstance(personas_list, list):
                        personas = [row_to_persona(p) for p in personas_list]
                except:
                    personas = None
            elif hasattr(personas_raw, '__iter__') and not isinstance(personas_raw, str):
                personas_list = list(personas_raw)
                if personas_list:
                    personas = [row_to_persona(p) for p in personas_list]
    except Exception:
        personas = None

    return UserBackbone(
        user_id=str(row.get("user_id")) if row.get("user_id") else "",
        user_name=row.get("user_name"),
        team_id=str(row.get("team_id")) if row.get("team_id") else None,
        team_name=row.get("team_name"),
        program_id=str(row.get("program_id")) if row.get("program_id") else None,
        program_name=row.get("program_name"),
        company_id=str(row.get("company_id")) if row.get("company_id") else None,
        company_name=row.get("company_name"),
        project_id=str(row.get("project_id")) if row.get("project_id") else None,
        project_name=row.get("project_name"),
        personas=personas,
    )
