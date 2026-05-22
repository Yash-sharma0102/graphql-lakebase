import strawberry
from typing import Optional


@strawberry.type
class MutationResponse:
    success: bool
    message: str
    id: Optional[str] = None


@strawberry.type
class UserCreated:
    success: bool
    message: str
    user_id: str
    user_name: str
    email: str
    display_name: str


@strawberry.type
class TeamCreated:
    success: bool
    message: str
    team_id: str
    team_name: str


@strawberry.type
class RoleCreated:
    success: bool
    message: str
    role_id: str
    role_name: str


@strawberry.type
class PersonaCreated:
    success: bool
    message: str
    persona_id: str
    persona_name: str


@strawberry.type
class ProgramCreated:
    success: bool
    message: str
    program_id: str
    program_name: str


@strawberry.type
class ProjectCreated:
    success: bool
    message: str
    project_id: str
    project_name: str


@strawberry.type
class CompanyCreated:
    success: bool
    message: str
    company_id: str
    company_name: str


@strawberry.type
class EdgeCreated:
    success: bool
    message: str
    src: str
    dst: str
    edge_type: str
