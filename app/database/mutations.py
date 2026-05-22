from app.config import get_settings


class VertexMutations:
    """CRUD operations on graph_vertices (silver)."""

    @staticmethod
    def get_table() -> str:
        return get_settings().graph_vertices_table

    @classmethod
    def create_user(cls, user_id: str, user_name: str, email: str, display_name: str) -> str:
        props = f"MAP('UserName', ARRAY('{user_name}'), 'Email', ARRAY('{email}'), 'DisplayName', ARRAY('{display_name}'))"
        return f"""
            INSERT INTO {cls.get_table()} (id, label, props)
            VALUES ('{user_id}', 'User', {props})
        """

    @classmethod
    def create_team(cls, team_id: str, team_name: str) -> str:
        props = f"MAP('Name', ARRAY('{team_name}'))"
        return f"""
            INSERT INTO {cls.get_table()} (id, label, props)
            VALUES ('{team_id}', 'Team', {props})
        """

    @classmethod
    def create_role(cls, role_id: str, role_name: str) -> str:
        props = f"MAP('Name', ARRAY('{role_name}'))"
        return f"""
            INSERT INTO {cls.get_table()} (id, label, props)
            VALUES ('{role_id}', 'Role', {props})
        """

    @classmethod
    def create_persona(cls, persona_id: str, persona_name: str) -> str:
        props = f"MAP('Name', ARRAY('{persona_name}'))"
        return f"""
            INSERT INTO {cls.get_table()} (id, label, props)
            VALUES ('{persona_id}', 'Persona', {props})
        """

    @classmethod
    def create_program(cls, program_id: str, program_name: str) -> str:
        props = f"MAP('Name', ARRAY('{program_name}'))"
        return f"""
            INSERT INTO {cls.get_table()} (id, label, props)
            VALUES ('{program_id}', 'Program', {props})
        """

    @classmethod
    def create_project(cls, project_id: str, project_name: str) -> str:
        props = f"MAP('Name', ARRAY('{project_name}'))"
        return f"""
            INSERT INTO {cls.get_table()} (id, label, props)
            VALUES ('{project_id}', 'Project', {props})
        """

    @classmethod
    def create_company(cls, company_id: str, company_name: str) -> str:
        props = f"MAP('Name', ARRAY('{company_name}'))"
        return f"""
            INSERT INTO {cls.get_table()} (id, label, props)
            VALUES ('{company_id}', 'Company', {props})
        """

    @classmethod
    def delete_vertex(cls, vertex_id: str) -> str:
        return f"""
            DELETE FROM {cls.get_table()}
            WHERE id = '{vertex_id}'
        """

    @classmethod
    def vertex_exists(cls, vertex_id: str) -> str:
        return f"""
            SELECT id, label FROM {cls.get_table()}
            WHERE id = '{vertex_id}'
            LIMIT 1
        """

    @classmethod
    def user_exists_by_name_or_email(cls, user_name: str, email: str) -> str:
        return f"""
            SELECT id, label, 
                   props['UserName'][0] as user_name,
                   props['Email'][0] as email
            FROM {cls.get_table()}
            WHERE label = 'User' 
              AND (
                  LOWER(props['UserName'][0]) = LOWER('{user_name}')
                  OR LOWER(props['Email'][0]) = LOWER('{email}')
              )
            LIMIT 1
        """

    @classmethod
    def vertex_exists_by_name(cls, label: str, name: str) -> str:
        return f"""
            SELECT id, label, props['Name'][0] as name 
            FROM {cls.get_table()}
            WHERE label = '{label}' 
              AND LOWER(props['Name'][0]) = LOWER('{name}')
            LIMIT 1
        """


class EdgeMutations:
    """CRUD operations on graph_edges (silver)."""

    @staticmethod
    def get_table() -> str:
        return get_settings().graph_edges_table

    @classmethod
    def create_edge(cls, src: str, dst: str, edge_type: str, props: str = "MAP()") -> str:
        return f"""
            INSERT INTO {cls.get_table()} (src, dst, type, props)
            VALUES ('{src}', '{dst}', '{edge_type}', {props})
        """

    @classmethod
    def assign_user_to_team(cls, team_id: str, user_id: str) -> str:
        """Team -HasUserRole-> User"""
        return cls.create_edge(team_id, user_id, "HasUserRole")

    @classmethod
    def assign_role_to_user(cls, role_id: str, user_id: str) -> str:
        """Role -HasUser-> User"""
        return cls.create_edge(role_id, user_id, "HasUser")

    @classmethod
    def assign_role_to_team(cls, team_id: str, role_id: str) -> str:
        """Team -HasRole-> Role"""
        return cls.create_edge(team_id, role_id, "HasRole")

    @classmethod
    def assign_persona_to_role(cls, persona_id: str, role_id: str) -> str:
        """Persona -HasRole-> Role"""
        return cls.create_edge(persona_id, role_id, "HasRole")

    @classmethod
    def assign_team_to_project(cls, project_id: str, team_id: str) -> str:
        """Project -HasTeam-> Team"""
        return cls.create_edge(project_id, team_id, "HasTeam")

    @classmethod
    def assign_program_to_team(cls, program_id: str, team_id: str) -> str:
        """Program -HasProgram-> Team"""
        return cls.create_edge(program_id, team_id, "HasProgram")

    @classmethod
    def assign_program_to_project(cls, project_id: str, program_id: str) -> str:
        """Project -HasProgram-> Program"""
        return cls.create_edge(project_id, program_id, "HasProgram")

    @classmethod
    def assign_company_to_program(cls, program_id: str, company_id: str) -> str:
        """Program -HasCompany-> Company"""
        return cls.create_edge(program_id, company_id, "HasCompany")

    @classmethod
    def delete_edge(cls, src: str, dst: str, edge_type: str) -> str:
        return f"""
            DELETE FROM {cls.get_table()}
            WHERE src = '{src}' AND dst = '{dst}' AND type = '{edge_type}'
        """

    @classmethod
    def delete_all_edges_for_vertex(cls, vertex_id: str) -> str:
        return f"""
            DELETE FROM {cls.get_table()}
            WHERE src = '{vertex_id}' OR dst = '{vertex_id}'
        """

    @classmethod
    def edge_exists(cls, src: str, dst: str, edge_type: str) -> str:
        return f"""
            SELECT src, dst, type FROM {cls.get_table()}
            WHERE src = '{src}' AND dst = '{dst}' AND type = '{edge_type}'
            LIMIT 1
        """
