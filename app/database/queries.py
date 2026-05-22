from app.config import get_settings


class SecurityQueries:
    """Queries against company_security_overview (gold)."""

    @staticmethod
    def get_table() -> str:
        return get_settings().company_security_table

    @classmethod
    def all_grants(cls, limit: int = 1000) -> str:
        return f"""
            SELECT 
                company_id, company_name,
                team_id, team_name,
                user_id, user_email, user_name, user_full_name,
                role_id, role_name,
                right_id, right_url, right_name,
                grant_path
            FROM {cls.get_table()}
            ORDER BY company_name, team_name, user_email
            LIMIT {limit}
        """

    @classmethod
    def by_company(cls, company_ref: str, limit: int = 1000) -> str:
        return f"""
            SELECT 
                company_id, company_name,
                team_id, team_name,
                user_id, user_email, user_name, user_full_name,
                role_id, role_name,
                right_id, right_url, right_name,
                grant_path
            FROM {cls.get_table()}
            WHERE company_id = '{company_ref}' 
               OR LOWER(company_name) = LOWER('{company_ref}')
            ORDER BY team_name, user_email
            LIMIT {limit}
        """

    @classmethod
    def by_team(cls, team_ref: str, limit: int = 1000, company_ref: str = None) -> str:
        company_clause = (
            f"AND (company_id = '{company_ref}' OR LOWER(company_name) = LOWER('{company_ref}'))"
            if company_ref else ""
        )
        return f"""
            SELECT
                company_id, company_name,
                team_id, team_name,
                user_id, user_email, user_name, user_full_name,
                role_id, role_name,
                right_id, right_url, right_name,
                grant_path
            FROM {cls.get_table()}
            WHERE (team_id = '{team_ref}'
               OR LOWER(team_name) = LOWER('{team_ref}'))
            {company_clause}
            ORDER BY user_email, right_url
            LIMIT {limit}
        """

    @classmethod
    def by_user(cls, user_ref: str, company_ref: str = None) -> str:
        company_clause = (
            f"AND (company_id = '{company_ref}' OR LOWER(company_name) = LOWER('{company_ref}'))"
            if company_ref else ""
        )
        return f"""
            SELECT
                company_id, company_name,
                team_id, team_name,
                user_id, user_email, user_name, user_full_name,
                role_id, role_name,
                right_id, right_url, right_name,
                grant_path
            FROM {cls.get_table()}
            WHERE (user_id = '{user_ref}'
               OR LOWER(user_email) = LOWER('{user_ref}')
               OR LOWER(user_name) = LOWER('{user_ref}'))
            {company_clause}
            ORDER BY company_name, team_name, right_url
        """

    @classmethod
    def users_with_right(cls, right_url: str, limit: int = 1000, company_ref: str = None) -> str:
        company_clause = (
            f"AND (company_id = '{company_ref}' OR LOWER(company_name) = LOWER('{company_ref}'))"
            if company_ref else ""
        )
        return f"""
            SELECT DISTINCT
                user_id, user_email, user_name, user_full_name,
                team_id, team_name,
                role_id, role_name,
                grant_path
            FROM {cls.get_table()}
            WHERE LOWER(right_url) = LOWER('{right_url}')
            {company_clause}
            ORDER BY user_email
            LIMIT {limit}
        """

    @classmethod
    def unique_companies(cls) -> str:
        return f"""
            SELECT DISTINCT company_id, company_name
            FROM {cls.get_table()}
            WHERE company_id IS NOT NULL
            ORDER BY company_name
        """

    @classmethod
    def unique_teams(cls, company_id: str = None) -> str:
        where_clause = f"WHERE company_id = '{company_id}'" if company_id else ""
        return f"""
            SELECT DISTINCT team_id, team_name, company_id, company_name
            FROM {cls.get_table()}
            {where_clause}
            ORDER BY team_name
        """

    @classmethod
    def unique_users(cls, team_id: str = None, limit: int = 1000, company_ref: str = None) -> str:
        conditions = []
        if team_id:
            conditions.append(f"team_id = '{team_id}'")
        if company_ref:
            conditions.append(f"(company_id = '{company_ref}' OR LOWER(company_name) = LOWER('{company_ref}'))")
        where_clause = "WHERE " + " AND ".join(conditions) if conditions else ""
        return f"""
            SELECT DISTINCT user_id, user_email, user_name, user_full_name
            FROM {cls.get_table()}
            {where_clause}
            ORDER BY user_email
            LIMIT {limit}
        """

    @classmethod
    def unique_roles(cls) -> str:
        return f"""
            SELECT DISTINCT role_id, role_name
            FROM {cls.get_table()}
            WHERE role_id IS NOT NULL
            ORDER BY role_name
        """

    @classmethod
    def unique_rights(cls) -> str:
        return f"""
            SELECT DISTINCT right_id, right_url, right_name
            FROM {cls.get_table()}
            WHERE right_id IS NOT NULL
            ORDER BY right_url
        """

    @classmethod
    def table_stats(cls) -> str:
        return f"""
            SELECT 
                COUNT(*) as total_grants,
                COUNT(DISTINCT company_id) as unique_companies,
                COUNT(DISTINCT team_id) as unique_teams,
                COUNT(DISTINCT user_id) as unique_users,
                COUNT(DISTINCT role_id) as unique_roles,
                COUNT(DISTINCT right_id) as unique_rights,
                MAX(_loaded_at) as last_refresh
            FROM {cls.get_table()}
        """


class RightsMatrixQueries:
    """Queries against rights_matrix (gold)."""

    @staticmethod
    def get_table() -> str:
        return get_settings().rights_matrix_table

    @classmethod
    def all_grants(cls, limit: int = 1000, company_ref: str = None) -> str:
        company_clause = (
            f"WHERE (company_id = '{company_ref}' OR LOWER(company_id) = LOWER('{company_ref}'))"
            if company_ref else ""
        )
        return f"""
            SELECT
                user_id, email, username, full_name,
                url as right_url, grant_scope, company_id
            FROM {cls.get_table()}
            {company_clause}
            ORDER BY email, url
            LIMIT {limit}
        """

    @classmethod
    def by_user(cls, user_ref: str, company_ref: str = None) -> str:
        company_clause = (
            f"AND (company_id = '{company_ref}' OR LOWER(company_id) = LOWER('{company_ref}'))"
            if company_ref else ""
        )
        return f"""
            SELECT
                user_id, email, username, full_name,
                url as right_url, grant_scope, company_id
            FROM {cls.get_table()}
            WHERE (user_id = '{user_ref}'
               OR LOWER(email) = LOWER('{user_ref}'))
            {company_clause}
            ORDER BY url
        """

    @classmethod
    def by_right_url(cls, right_url: str, limit: int = 1000, company_ref: str = None) -> str:
        company_clause = (
            f"AND (company_id = '{company_ref}' OR LOWER(company_id) = LOWER('{company_ref}'))"
            if company_ref else ""
        )
        return f"""
            SELECT
                user_id, email, username, full_name,
                url as right_url, grant_scope, company_id
            FROM {cls.get_table()}
            WHERE LOWER(url) = LOWER('{right_url}')
            {company_clause}
            ORDER BY email
            LIMIT {limit}
        """

    @classmethod
    def by_right_urls(cls, right_urls: list, limit: int = 1000, company_ref: str = None) -> str:
        # Lowercase each URL in Python; the IN list compares against LOWER(url).
        # LOWER('a', 'b') is invalid in Postgres — must be one arg per call.
        urls_lower = ", ".join(f"'{u.lower()}'" for u in right_urls)
        company_clause = (
            f"AND (company_id = '{company_ref}' OR LOWER(company_id) = LOWER('{company_ref}'))"
            if company_ref else ""
        )
        return f"""
            SELECT
                user_id, email, username, full_name,
                url as right_url, grant_scope, company_id
            FROM {cls.get_table()}
            WHERE LOWER(url) IN ({urls_lower})
            {company_clause}
            ORDER BY email, url
            LIMIT {limit}
        """

    @classmethod
    def matrix_wide(cls, right_urls: list, limit: int = 1000, company_ref: str = None) -> str:
        """Pivot query: one row per user, one column per right URL."""
        pivot_cols = ", ".join([
            f'MAX(CASE WHEN LOWER(url) = LOWER(\'{url}\') THEN grant_scope END) as "{url}"'
            for url in right_urls
        ])
        company_clause = (
            f"WHERE (company_id = '{company_ref}' OR LOWER(company_id) = LOWER('{company_ref}'))"
            if company_ref else ""
        )
        return f"""
            SELECT
                user_id, email, username, full_name,
                {pivot_cols}
            FROM {cls.get_table()}
            {company_clause}
            GROUP BY user_id, email, username, full_name
            ORDER BY email
            LIMIT {limit}
        """

    @classmethod
    def unique_right_urls(cls, company_ref: str = None) -> str:
        company_clause = (
            f"WHERE (company_id = '{company_ref}' OR LOWER(company_id) = LOWER('{company_ref}'))"
            if company_ref else ""
        )
        return f"""
            SELECT DISTINCT url as right_url
            FROM {cls.get_table()}
            {company_clause}
            ORDER BY 1
        """

    @classmethod
    def table_stats(cls, company_ref: str = None) -> str:
        company_clause = (
            f"WHERE (company_id = '{company_ref}' OR LOWER(company_id) = LOWER('{company_ref}'))"
            if company_ref else ""
        )
        return f"""
            SELECT
                COUNT(*) as total_grants,
                COUNT(DISTINCT user_id) as unique_users,
                COUNT(DISTINCT url) as unique_rights
            FROM {cls.get_table()}
            {company_clause}
        """


class UserRightsContextQueries:
    """Queries against user_rights_context (gold). Full chain: User > Org > Role > Right > Category."""

    @staticmethod
    def get_table() -> str:
        return get_settings().user_rights_context_table

    @classmethod
    def all_rows(cls, limit: int = 1000) -> str:
        return f"""
            SELECT 
                user_id, user_name, user_email,
                company_id, company_name,
                program_id, program_name,
                project_id, project_name,
                team_id, team_name,
                role_id, role_name,
                access_type,
                right_id, right_url, right_name,
                category_id, category_name
            FROM {cls.get_table()}
            ORDER BY user_name, team_name, role_name
            LIMIT {limit}
        """

    @classmethod
    def by_user(cls, user_ref: str) -> str:
        return f"""
            SELECT 
                user_id, user_name, user_email,
                company_id, company_name,
                program_id, program_name,
                project_id, project_name,
                team_id, team_name,
                role_id, role_name,
                access_type,
                right_id, right_url, right_name,
                category_id, category_name
            FROM {cls.get_table()}
            WHERE user_id = '{user_ref}'
               OR LOWER(user_email) = LOWER('{user_ref}')
               OR LOWER(user_name) = LOWER('{user_ref}')
            ORDER BY team_name, role_name, right_url
        """

    @classmethod
    def by_team(cls, team_ref: str, limit: int = 1000) -> str:
        return f"""
            SELECT 
                user_id, user_name, user_email,
                company_id, company_name,
                program_id, program_name,
                project_id, project_name,
                team_id, team_name,
                role_id, role_name,
                access_type,
                right_id, right_url, right_name,
                category_id, category_name
            FROM {cls.get_table()}
            WHERE team_id = '{team_ref}'
               OR LOWER(team_name) = LOWER('{team_ref}')
            ORDER BY user_name, role_name, right_url
            LIMIT {limit}
        """

    @classmethod
    def by_company(cls, company_ref: str, limit: int = 1000) -> str:
        return f"""
            SELECT 
                user_id, user_name, user_email,
                company_id, company_name,
                program_id, program_name,
                project_id, project_name,
                team_id, team_name,
                role_id, role_name,
                access_type,
                right_id, right_url, right_name,
                category_id, category_name
            FROM {cls.get_table()}
            WHERE company_id = '{company_ref}'
               OR LOWER(company_name) = LOWER('{company_ref}')
            ORDER BY user_name, team_name, role_name
            LIMIT {limit}
        """

    @classmethod
    def by_role(cls, role_ref: str, limit: int = 1000) -> str:
        return f"""
            SELECT 
                user_id, user_name, user_email,
                company_id, company_name,
                program_id, program_name,
                project_id, project_name,
                team_id, team_name,
                role_id, role_name,
                access_type,
                right_id, right_url, right_name,
                category_id, category_name
            FROM {cls.get_table()}
            WHERE role_id = '{role_ref}'
               OR LOWER(role_name) = LOWER('{role_ref}')
            ORDER BY user_name, right_url
            LIMIT {limit}
        """

    @classmethod
    def by_right(cls, right_ref: str, limit: int = 1000) -> str:
        return f"""
            SELECT 
                user_id, user_name, user_email,
                company_id, company_name,
                program_id, program_name,
                project_id, project_name,
                team_id, team_name,
                role_id, role_name,
                access_type,
                right_id, right_url, right_name,
                category_id, category_name
            FROM {cls.get_table()}
            WHERE right_id = '{right_ref}'
               OR LOWER(right_url) = LOWER('{right_ref}')
               OR LOWER(right_name) = LOWER('{right_ref}')
            ORDER BY user_name, team_name
            LIMIT {limit}
        """

    @classmethod
    def by_category(cls, category_ref: str, limit: int = 1000) -> str:
        return f"""
            SELECT 
                user_id, user_name, user_email,
                company_id, company_name,
                program_id, program_name,
                project_id, project_name,
                team_id, team_name,
                role_id, role_name,
                access_type,
                right_id, right_url, right_name,
                category_id, category_name
            FROM {cls.get_table()}
            WHERE category_id = '{category_ref}'
               OR LOWER(category_name) = LOWER('{category_ref}')
            ORDER BY user_name, right_url
            LIMIT {limit}
        """

    @classmethod
    def by_access_type(cls, access_type: str, limit: int = 1000) -> str:
        return f"""
            SELECT 
                user_id, user_name, user_email,
                company_id, company_name,
                program_id, program_name,
                project_id, project_name,
                team_id, team_name,
                role_id, role_name,
                access_type,
                right_id, right_url, right_name,
                category_id, category_name
            FROM {cls.get_table()}
            WHERE LOWER(access_type) = LOWER('{access_type}')
            ORDER BY user_name, team_name, role_name
            LIMIT {limit}
        """

    @classmethod
    def by_program(cls, program_ref: str, limit: int = 1000) -> str:
        return f"""
            SELECT 
                user_id, user_name, user_email,
                company_id, company_name,
                program_id, program_name,
                project_id, project_name,
                team_id, team_name,
                role_id, role_name,
                access_type,
                right_id, right_url, right_name,
                category_id, category_name
            FROM {cls.get_table()}
            WHERE program_id = '{program_ref}'
               OR LOWER(program_name) = LOWER('{program_ref}')
            ORDER BY user_name, team_name
            LIMIT {limit}
        """

    @classmethod
    def by_project(cls, project_ref: str, limit: int = 1000) -> str:
        return f"""
            SELECT 
                user_id, user_name, user_email,
                company_id, company_name,
                program_id, program_name,
                project_id, project_name,
                team_id, team_name,
                role_id, role_name,
                access_type,
                right_id, right_url, right_name,
                category_id, category_name
            FROM {cls.get_table()}
            WHERE project_id = '{project_ref}'
               OR LOWER(project_name) = LOWER('{project_ref}')
            ORDER BY user_name, team_name
            LIMIT {limit}
        """

    @classmethod
    def unique_categories(cls) -> str:
        return f"""
            SELECT DISTINCT category_id, category_name
            FROM {cls.get_table()}
            WHERE category_id IS NOT NULL
            ORDER BY category_name
        """

    @classmethod
    def table_stats(cls) -> str:
        return f"""
            SELECT 
                COUNT(*) as total_rows,
                COUNT(DISTINCT user_id) as unique_users,
                COUNT(DISTINCT company_id) as unique_companies,
                COUNT(DISTINCT program_id) as unique_programs,
                COUNT(DISTINCT project_id) as unique_projects,
                COUNT(DISTINCT team_id) as unique_teams,
                COUNT(DISTINCT role_id) as unique_roles,
                COUNT(DISTINCT right_id) as unique_rights,
                COUNT(DISTINCT category_id) as unique_categories,
                MAX(_loaded_at) as last_refresh
            FROM {cls.get_table()}
        """


class AllDataQueries:
    """Queries for all-data views (no user filter). Team-role, role-right, team associations, etc."""

    @staticmethod
    def team_roles() -> str:
        """All distinct team-to-role mappings (from silver flat table)."""
        table = get_settings().team_roles_flat_table
        return f"""
            SELECT
                team_id, team_name,
                role_id, role_name
            FROM {table}
            ORDER BY team_name, role_name
        """

    @staticmethod
    def role_rights() -> str:
        """All distinct role-to-right mappings (from silver flat table)."""
        table = get_settings().role_rights_flat_table
        return f"""
            SELECT DISTINCT
                role_id, role_name,
                right_id, right_name, right_url
            FROM {table}
            WHERE role_id IS NOT NULL AND right_id IS NOT NULL
            ORDER BY role_name, right_url
        """

    @staticmethod
    def team_associations() -> str:
        """All distinct team-to-company/program/project associations.

        Reassembled from team_associations_flat (one row per parent) into the
        wide shape (one row per (team, company, program, project) combination)
        by pivoting on parent_label and cross-joining the three parent kinds.
        """
        table = get_settings().team_associations_flat_table
        return f"""
            WITH team_companies AS (
                SELECT team_id, parent_id AS company_id, parent_name AS company_name
                FROM {table} WHERE parent_label = 'Company'
            ),
            team_programs AS (
                SELECT team_id, parent_id AS program_id, parent_name AS program_name
                FROM {table} WHERE parent_label = 'Program'
            ),
            team_projects AS (
                SELECT team_id, parent_id AS project_id, parent_name AS project_name
                FROM {table} WHERE parent_label = 'Project'
            )
            SELECT
                t.team_id, t.team_name,
                tc.company_id, tc.company_name,
                tpg.program_id, tpg.program_name,
                tpj.project_id, tpj.project_name
            FROM (SELECT DISTINCT team_id, team_name FROM {table}) t
            LEFT JOIN team_companies tc ON tc.team_id = t.team_id
            LEFT JOIN team_programs  tpg ON tpg.team_id = t.team_id
            LEFT JOIN team_projects  tpj ON tpj.team_id = t.team_id
            ORDER BY t.team_name, tc.company_name, tpg.program_name, tpj.project_name
        """

    @staticmethod
    def roles_with_personas() -> str:
        """All roles with their persona mapping (from silver flat table)."""
        table = get_settings().roles_with_personas_flat_table
        return f"""
            SELECT
                role_id, role_name,
                persona_id, persona_name
            FROM {table}
            ORDER BY role_name, persona_name
        """

    @staticmethod
    def right_groups() -> str:
        """All right groups (categories) with parent hierarchy. Requires right_groups table."""
        table = get_settings().right_groups_table
        return f"""
            SELECT
                right_group_id,
                right_group_name,
                parent_id
            FROM {table}
            ORDER BY parent_id NULLS FIRST, right_group_name
        """

    @staticmethod
    def rights_with_groups() -> str:
        """All distinct rights with their right group (category) assignment (from silver flat table)."""
        table = get_settings().rightgroup_rights_flat_table
        return f"""
            SELECT DISTINCT
                right_id, right_name, right_url,
                right_group_id, right_group_name
            FROM {table}
            WHERE right_id IS NOT NULL
            ORDER BY right_group_name, right_url
        """


class BackboneQueries:
    """Queries against user_backbone (gold). Hierarchy: User > Team > Program > Company > Project."""

    @staticmethod
    def get_table() -> str:
        return get_settings().user_backbone_table

    @classmethod
    def all_users(cls, limit: int = 1000) -> str:
        return f"""
            SELECT DISTINCT
                user_id, user_name,
                team_id, team_name,
                program_id, program_name,
                company_id, company_name,
                project_id, project_name,
                personas
            FROM {cls.get_table()}
            ORDER BY user_name
            LIMIT {limit}
        """

    @classmethod
    def by_user(cls, user_ref: str) -> str:
        return f"""
            SELECT DISTINCT
                user_id, user_name,
                team_id, team_name,
                program_id, program_name,
                company_id, company_name,
                project_id, project_name,
                personas
            FROM {cls.get_table()}
            WHERE user_id = '{user_ref}'
               OR LOWER(user_name) = LOWER('{user_ref}')
            ORDER BY team_name, program_name
        """

    @classmethod
    def by_team(cls, team_ref: str, limit: int = 1000) -> str:
        return f"""
            SELECT DISTINCT
                user_id, user_name,
                team_id, team_name,
                program_id, program_name,
                company_id, company_name,
                project_id, project_name,
                personas
            FROM {cls.get_table()}
            WHERE team_id = '{team_ref}'
               OR LOWER(team_name) = LOWER('{team_ref}')
            ORDER BY user_name
            LIMIT {limit}
        """

    @classmethod
    def by_program(cls, program_ref: str, limit: int = 1000) -> str:
        return f"""
            SELECT DISTINCT
                user_id, user_name,
                team_id, team_name,
                program_id, program_name,
                company_id, company_name,
                project_id, project_name,
                personas
            FROM {cls.get_table()}
            WHERE program_id = '{program_ref}'
               OR LOWER(program_name) = LOWER('{program_ref}')
            ORDER BY user_name
            LIMIT {limit}
        """

    @classmethod
    def by_company(cls, company_ref: str, limit: int = 1000) -> str:
        return f"""
            SELECT DISTINCT
                user_id, user_name,
                team_id, team_name,
                program_id, program_name,
                company_id, company_name,
                project_id, project_name,
                personas
            FROM {cls.get_table()}
            WHERE company_id = '{company_ref}'
               OR LOWER(company_name) = LOWER('{company_ref}')
            ORDER BY user_name
            LIMIT {limit}
        """

    @classmethod
    def by_project(cls, project_ref: str, limit: int = 1000) -> str:
        return f"""
            SELECT DISTINCT
                user_id, user_name,
                team_id, team_name,
                program_id, program_name,
                company_id, company_name,
                project_id, project_name,
                personas
            FROM {cls.get_table()}
            WHERE project_id = '{project_ref}'
               OR LOWER(project_name) = LOWER('{project_ref}')
            ORDER BY user_name
            LIMIT {limit}
        """

    @classmethod
    def users_with_persona(cls, persona_ref: str, limit: int = 1000, company_ref: str = None) -> str:
        company_clause = (
            f"AND (company_id = '{company_ref}' OR LOWER(company_name) = LOWER('{company_ref}'))"
            if company_ref else ""
        )
        return f"""
            SELECT DISTINCT
                user_id, user_name,
                team_id, team_name,
                program_id, program_name,
                company_id, company_name,
                project_id, project_name,
                personas
            FROM {cls.get_table()}
            WHERE size(filter(personas, x -> x.persona_id = '{persona_ref}'
                OR lower(x.persona_name) = lower('{persona_ref}'))) > 0
            {company_clause}
            ORDER BY user_name
            LIMIT {limit}
        """

    @classmethod
    def unique_programs(cls, company_ref: str = None) -> str:
        company_clause = (
            f"AND (company_id = '{company_ref}' OR LOWER(company_name) = LOWER('{company_ref}'))"
            if company_ref else ""
        )
        return f"""
            SELECT DISTINCT program_id, program_name
            FROM {cls.get_table()}
            WHERE program_id IS NOT NULL {company_clause}
            ORDER BY program_name
        """

    @classmethod
    def unique_projects(cls, company_ref: str = None) -> str:
        company_clause = (
            f"AND (company_id = '{company_ref}' OR LOWER(company_name) = LOWER('{company_ref}'))"
            if company_ref else ""
        )
        return f"""
            SELECT DISTINCT project_id, project_name
            FROM {cls.get_table()}
            WHERE project_id IS NOT NULL {company_clause}
            ORDER BY project_name
        """

    @classmethod
    def unique_personas(cls, company_ref: str = None) -> str:
        company_clause = (
            f"WHERE company_id = '{company_ref}' OR LOWER(company_name) = LOWER('{company_ref}')"
            if company_ref else ""
        )
        return f"""
            SELECT DISTINCT persona_id, persona_name
            FROM (
                SELECT explode(personas) AS p
                FROM {cls.get_table()}
                {company_clause}
            )
            WHERE persona_id IS NOT NULL
            ORDER BY persona_name
        """

    @classmethod
    def table_stats(cls) -> str:
        return f"""
            SELECT 
                COUNT(*) as total_rows,
                COUNT(DISTINCT user_id) as unique_users,
                COUNT(DISTINCT team_id) as unique_teams,
                COUNT(DISTINCT program_id) as unique_programs,
                COUNT(DISTINCT company_id) as unique_companies,
                COUNT(DISTINCT project_id) as unique_projects
            FROM {cls.get_table()}
        """
