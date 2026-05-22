from pydantic_settings import BaseSettings
from functools import lru_cache


class Settings(BaseSettings):
    # Lakebase (PostgreSQL) connection
    lakebase_host: str = "ep-round-dream-ebs34iwp.database.southcentralus.azuredatabricks.net"
    lakebase_port: int = 5432
    lakebase_db: str = "databricks_postgres"
    lakebase_user: str = "yash.sharma@statusneo.com"
    lakebase_password: str  # set in .env — use a Databricks PAT

    # Schema where Gold tables live in Lakebase
    lakebase_schema: str = "public"

    api_host: str = "0.0.0.0"
    api_port: int = 8000
    debug: bool = False

    # Gold tables (PostgreSQL — schema.table)
    @property
    def company_security_table(self) -> str:
        return f"{self.lakebase_schema}.company_security_overview"

    @property
    def rights_matrix_table(self) -> str:
        return f"{self.lakebase_schema}.rights_matrix"

    @property
    def user_backbone_table(self) -> str:
        return f"{self.lakebase_schema}.user_backbone"

    @property
    def user_rights_context_table(self) -> str:
        return f"{self.lakebase_schema}.user_rights_context"

    @property
    def right_groups_table(self) -> str:
        return f"{self.lakebase_schema}.right_groups"

    # Silver flat tables (PostgreSQL — schema.table)
    @property
    def team_roles_flat_table(self) -> str:
        return f"{self.lakebase_schema}.team_roles_flat"

    @property
    def roles_with_personas_flat_table(self) -> str:
        return f"{self.lakebase_schema}.roles_with_personas_flat"

    @property
    def role_rights_flat_table(self) -> str:
        return f"{self.lakebase_schema}.role_rights_flat"

    @property
    def rightgroup_rights_flat_table(self) -> str:
        return f"{self.lakebase_schema}.rightgroup_rights_flat"

    @property
    def team_associations_flat_table(self) -> str:
        return f"{self.lakebase_schema}.team_associations_flat"

    class Config:
        env_file = ".env"
        env_file_encoding = "utf-8"


@lru_cache()
def get_settings() -> Settings:
    return Settings()
