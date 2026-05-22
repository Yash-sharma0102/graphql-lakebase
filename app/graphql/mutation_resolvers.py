import strawberry
from typing import Optional
import logging
import uuid

from app.database import execute_query, fetch_one
from app.database.mutations import VertexMutations, EdgeMutations
from app.graphql.mutation_types import (
    MutationResponse,
    UserCreated, TeamCreated, RoleCreated,
    PersonaCreated, ProgramCreated, ProjectCreated, CompanyCreated,
    EdgeCreated,
)

logger = logging.getLogger(__name__)


def generate_uuid7() -> str:
    try:
        import uuid6
        return str(uuid6.uuid7())
    except ImportError:
        return str(uuid.uuid4())


@strawberry.type
class Mutation:

    @strawberry.mutation(description="Create a new User vertex")
    def create_user(
        self,
        user_name: str,
        email: Optional[str] = None,
        display_name: Optional[str] = None,
        user_id: Optional[str] = None,
    ) -> UserCreated:
        try:
            if not email:
                email = user_name
            if not display_name:
                display_name = user_name

            check_query = VertexMutations.user_exists_by_name_or_email(user_name, email)
            existing = fetch_one(check_query)
            if existing:
                return UserCreated(
                    success=False,
                    message=f"User already exists with ID '{existing.get('id')}' (userName: {existing.get('user_name')}, email: {existing.get('email')})",
                    user_id=existing.get('id', ''),
                    user_name=user_name,
                    email=email,
                    display_name=display_name,
                )

            if not user_id:
                user_id = generate_uuid7()

            query = VertexMutations.create_user(user_id, user_name, email, display_name)
            execute_query(query)
            logger.info(f"Created user: {user_id} ({user_name})")

            return UserCreated(
                success=True,
                message=f"User '{user_name}' created successfully",
                user_id=user_id,
                user_name=user_name,
                email=email,
                display_name=display_name,
            )

        except Exception as e:
            logger.error(f"Error creating user: {e}")
            return UserCreated(
                success=False, message=f"Error: {str(e)}",
                user_id=user_id or "", user_name=user_name,
                email=email or user_name, display_name=display_name or user_name,
            )

    @strawberry.mutation(description="Create a new Team vertex")
    def create_team(self, team_name: str, team_id: Optional[str] = None) -> TeamCreated:
        try:
            existing = fetch_one(VertexMutations.vertex_exists_by_name('Team', team_name))
            if existing:
                return TeamCreated(
                    success=False,
                    message=f"Team '{team_name}' already exists with ID '{existing.get('id')}'",
                    team_id=existing.get('id', ''), team_name=team_name,
                )

            if not team_id:
                team_id = generate_uuid7()

            execute_query(VertexMutations.create_team(team_id, team_name))
            logger.info(f"Created team: {team_id} ({team_name})")

            return TeamCreated(
                success=True,
                message=f"Team '{team_name}' created successfully",
                team_id=team_id, team_name=team_name,
            )

        except Exception as e:
            logger.error(f"Error creating team: {e}")
            return TeamCreated(success=False, message=f"Error: {str(e)}", team_id=team_id or "", team_name=team_name)

    @strawberry.mutation(description="Create a new Role vertex")
    def create_role(self, role_name: str, role_id: Optional[str] = None) -> RoleCreated:
        try:
            existing = fetch_one(VertexMutations.vertex_exists_by_name('Role', role_name))
            if existing:
                return RoleCreated(
                    success=False,
                    message=f"Role '{role_name}' already exists with ID '{existing.get('id')}'",
                    role_id=existing.get('id', ''), role_name=role_name,
                )

            if not role_id:
                role_id = generate_uuid7()

            execute_query(VertexMutations.create_role(role_id, role_name))
            logger.info(f"Created role: {role_id} ({role_name})")

            return RoleCreated(
                success=True,
                message=f"Role '{role_name}' created successfully",
                role_id=role_id, role_name=role_name,
            )

        except Exception as e:
            logger.error(f"Error creating role: {e}")
            return RoleCreated(success=False, message=f"Error: {str(e)}", role_id=role_id or "", role_name=role_name)

    @strawberry.mutation(description="Create a new Persona vertex")
    def create_persona(self, persona_name: str, persona_id: Optional[str] = None) -> PersonaCreated:
        try:
            existing = fetch_one(VertexMutations.vertex_exists_by_name('Persona', persona_name))
            if existing:
                return PersonaCreated(
                    success=False,
                    message=f"Persona '{persona_name}' already exists with ID '{existing.get('id')}'",
                    persona_id=existing.get('id', ''), persona_name=persona_name,
                )

            if not persona_id:
                persona_id = generate_uuid7()

            execute_query(VertexMutations.create_persona(persona_id, persona_name))
            logger.info(f"Created persona: {persona_id} ({persona_name})")

            return PersonaCreated(
                success=True,
                message=f"Persona '{persona_name}' created successfully",
                persona_id=persona_id, persona_name=persona_name,
            )

        except Exception as e:
            logger.error(f"Error creating persona: {e}")
            return PersonaCreated(success=False, message=f"Error: {str(e)}", persona_id=persona_id or "", persona_name=persona_name)

    @strawberry.mutation(description="Create a new Program vertex")
    def create_program(self, program_name: str, program_id: Optional[str] = None) -> ProgramCreated:
        try:
            existing = fetch_one(VertexMutations.vertex_exists_by_name('Program', program_name))
            if existing:
                return ProgramCreated(
                    success=False,
                    message=f"Program '{program_name}' already exists with ID '{existing.get('id')}'",
                    program_id=existing.get('id', ''), program_name=program_name,
                )

            if not program_id:
                program_id = generate_uuid7()

            execute_query(VertexMutations.create_program(program_id, program_name))
            logger.info(f"Created program: {program_id} ({program_name})")

            return ProgramCreated(
                success=True,
                message=f"Program '{program_name}' created successfully",
                program_id=program_id, program_name=program_name,
            )

        except Exception as e:
            logger.error(f"Error creating program: {e}")
            return ProgramCreated(success=False, message=f"Error: {str(e)}", program_id=program_id or "", program_name=program_name)

    @strawberry.mutation(description="Create a new Project vertex")
    def create_project(self, project_name: str, project_id: Optional[str] = None) -> ProjectCreated:
        try:
            existing = fetch_one(VertexMutations.vertex_exists_by_name('Project', project_name))
            if existing:
                return ProjectCreated(
                    success=False,
                    message=f"Project '{project_name}' already exists with ID '{existing.get('id')}'",
                    project_id=existing.get('id', ''), project_name=project_name,
                )

            if not project_id:
                project_id = generate_uuid7()

            execute_query(VertexMutations.create_project(project_id, project_name))
            logger.info(f"Created project: {project_id} ({project_name})")

            return ProjectCreated(
                success=True,
                message=f"Project '{project_name}' created successfully",
                project_id=project_id, project_name=project_name,
            )

        except Exception as e:
            logger.error(f"Error creating project: {e}")
            return ProjectCreated(success=False, message=f"Error: {str(e)}", project_id=project_id or "", project_name=project_name)

    @strawberry.mutation(description="Create a new Company vertex")
    def create_company(self, company_name: str, company_id: Optional[str] = None) -> CompanyCreated:
        try:
            existing = fetch_one(VertexMutations.vertex_exists_by_name('Company', company_name))
            if existing:
                return CompanyCreated(
                    success=False,
                    message=f"Company '{company_name}' already exists with ID '{existing.get('id')}'",
                    company_id=existing.get('id', ''), company_name=company_name,
                )

            if not company_id:
                company_id = generate_uuid7()

            execute_query(VertexMutations.create_company(company_id, company_name))
            logger.info(f"Created company: {company_id} ({company_name})")

            return CompanyCreated(
                success=True,
                message=f"Company '{company_name}' created successfully",
                company_id=company_id, company_name=company_name,
            )

        except Exception as e:
            logger.error(f"Error creating company: {e}")
            return CompanyCreated(success=False, message=f"Error: {str(e)}", company_id=company_id or "", company_name=company_name)

    # -- edge mutations --

    @strawberry.mutation(description="Assign user to team (Team -HasUserRole-> User)")
    def assign_user_to_team(self, team_id: str, user_id: str) -> EdgeCreated:
        try:
            if fetch_one(EdgeMutations.edge_exists(team_id, user_id, "HasUserRole")):
                return EdgeCreated(success=False, message="User already assigned to team",
                                   src=team_id, dst=user_id, edge_type="HasUserRole")

            execute_query(EdgeMutations.assign_user_to_team(team_id, user_id))
            logger.info(f"Assigned user {user_id} to team {team_id}")
            return EdgeCreated(success=True, message="User assigned to team",
                               src=team_id, dst=user_id, edge_type="HasUserRole")
        except Exception as e:
            logger.error(f"Error: {e}")
            return EdgeCreated(success=False, message=str(e), src=team_id, dst=user_id, edge_type="HasUserRole")

    @strawberry.mutation(description="Assign role to user (Role -HasUser-> User)")
    def assign_role_to_user(self, role_id: str, user_id: str) -> EdgeCreated:
        try:
            if fetch_one(EdgeMutations.edge_exists(role_id, user_id, "HasUser")):
                return EdgeCreated(success=False, message="Role already assigned to user",
                                   src=role_id, dst=user_id, edge_type="HasUser")

            execute_query(EdgeMutations.assign_role_to_user(role_id, user_id))
            logger.info(f"Assigned role {role_id} to user {user_id}")
            return EdgeCreated(success=True, message="Role assigned to user",
                               src=role_id, dst=user_id, edge_type="HasUser")
        except Exception as e:
            logger.error(f"Error: {e}")
            return EdgeCreated(success=False, message=str(e), src=role_id, dst=user_id, edge_type="HasUser")

    @strawberry.mutation(description="Assign role to team (Team -HasRole-> Role)")
    def assign_role_to_team(self, team_id: str, role_id: str) -> EdgeCreated:
        try:
            if fetch_one(EdgeMutations.edge_exists(team_id, role_id, "HasRole")):
                return EdgeCreated(success=False, message="Role already assigned to team",
                                   src=team_id, dst=role_id, edge_type="HasRole")

            execute_query(EdgeMutations.assign_role_to_team(team_id, role_id))
            logger.info(f"Assigned role {role_id} to team {team_id}")
            return EdgeCreated(success=True, message="Role assigned to team",
                               src=team_id, dst=role_id, edge_type="HasRole")
        except Exception as e:
            logger.error(f"Error: {e}")
            return EdgeCreated(success=False, message=str(e), src=team_id, dst=role_id, edge_type="HasRole")

    @strawberry.mutation(description="Assign persona to role (Persona -HasRole-> Role)")
    def assign_persona_to_role(self, persona_id: str, role_id: str) -> EdgeCreated:
        try:
            if fetch_one(EdgeMutations.edge_exists(persona_id, role_id, "HasRole")):
                return EdgeCreated(success=False, message="Persona already assigned to role",
                                   src=persona_id, dst=role_id, edge_type="HasRole")

            execute_query(EdgeMutations.assign_persona_to_role(persona_id, role_id))
            logger.info(f"Assigned persona {persona_id} to role {role_id}")
            return EdgeCreated(success=True, message="Persona assigned to role",
                               src=persona_id, dst=role_id, edge_type="HasRole")
        except Exception as e:
            logger.error(f"Error: {e}")
            return EdgeCreated(success=False, message=str(e), src=persona_id, dst=role_id, edge_type="HasRole")

    @strawberry.mutation(description="Assign team to project (Project -HasTeam-> Team)")
    def assign_team_to_project(self, project_id: str, team_id: str) -> EdgeCreated:
        try:
            if fetch_one(EdgeMutations.edge_exists(project_id, team_id, "HasTeam")):
                return EdgeCreated(success=False, message="Team already assigned to project",
                                   src=project_id, dst=team_id, edge_type="HasTeam")

            execute_query(EdgeMutations.assign_team_to_project(project_id, team_id))
            logger.info(f"Assigned team {team_id} to project {project_id}")
            return EdgeCreated(success=True, message="Team assigned to project",
                               src=project_id, dst=team_id, edge_type="HasTeam")
        except Exception as e:
            logger.error(f"Error: {e}")
            return EdgeCreated(success=False, message=str(e), src=project_id, dst=team_id, edge_type="HasTeam")

    @strawberry.mutation(description="Assign program to team (Program -HasProgram-> Team)")
    def assign_program_to_team(self, program_id: str, team_id: str) -> EdgeCreated:
        try:
            if fetch_one(EdgeMutations.edge_exists(program_id, team_id, "HasProgram")):
                return EdgeCreated(success=False, message="Program already assigned to team",
                                   src=program_id, dst=team_id, edge_type="HasProgram")

            execute_query(EdgeMutations.assign_program_to_team(program_id, team_id))
            logger.info(f"Assigned program {program_id} to team {team_id}")
            return EdgeCreated(success=True, message="Program assigned to team",
                               src=program_id, dst=team_id, edge_type="HasProgram")
        except Exception as e:
            logger.error(f"Error: {e}")
            return EdgeCreated(success=False, message=str(e), src=program_id, dst=team_id, edge_type="HasProgram")

    @strawberry.mutation(description="Assign company to program (Program -HasCompany-> Company)")
    def assign_company_to_program(self, program_id: str, company_id: str) -> EdgeCreated:
        try:
            if fetch_one(EdgeMutations.edge_exists(program_id, company_id, "HasCompany")):
                return EdgeCreated(success=False, message="Company already assigned to program",
                                   src=program_id, dst=company_id, edge_type="HasCompany")

            execute_query(EdgeMutations.assign_company_to_program(program_id, company_id))
            logger.info(f"Assigned company {company_id} to program {program_id}")
            return EdgeCreated(success=True, message="Company assigned to program",
                               src=program_id, dst=company_id, edge_type="HasCompany")
        except Exception as e:
            logger.error(f"Error: {e}")
            return EdgeCreated(success=False, message=str(e), src=program_id, dst=company_id, edge_type="HasCompany")

    # -- delete mutations --

    @strawberry.mutation(description="Delete a vertex and its connected edges")
    def delete_vertex(self, vertex_id: str) -> MutationResponse:
        try:
            if not fetch_one(VertexMutations.vertex_exists(vertex_id)):
                return MutationResponse(success=False, message=f"Vertex '{vertex_id}' not found", id=vertex_id)

            execute_query(EdgeMutations.delete_all_edges_for_vertex(vertex_id))
            execute_query(VertexMutations.delete_vertex(vertex_id))
            logger.info(f"Deleted vertex: {vertex_id}")

            return MutationResponse(success=True, message="Vertex and connected edges deleted", id=vertex_id)

        except Exception as e:
            logger.error(f"Error deleting vertex: {e}")
            return MutationResponse(success=False, message=str(e), id=vertex_id)

    @strawberry.mutation(description="Delete a specific edge between two vertices")
    def delete_edge(self, src: str, dst: str, edge_type: str) -> MutationResponse:
        try:
            if not fetch_one(EdgeMutations.edge_exists(src, dst, edge_type)):
                return MutationResponse(success=False, message="Edge not found", id=f"{src}->{dst}")

            execute_query(EdgeMutations.delete_edge(src, dst, edge_type))
            logger.info(f"Deleted edge: {src} -[{edge_type}]-> {dst}")

            return MutationResponse(success=True, message="Edge deleted", id=f"{src}->{dst}")

        except Exception as e:
            logger.error(f"Error deleting edge: {e}")
            return MutationResponse(success=False, message=str(e), id=f"{src}->{dst}")
