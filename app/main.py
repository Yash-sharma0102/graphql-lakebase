from fastapi import FastAPI, Request
from fastapi.middleware.cors import CORSMiddleware
from strawberry.fastapi import GraphQLRouter
import logging

from app.graphql import schema
from app.config import get_settings
from app.auth.tenant import resolve_tenant

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s - %(name)s - %(levelname)s - %(message)s"
)
logger = logging.getLogger(__name__)

app = FastAPI(
    title="GraphQL Delta API",
    description="GraphQL abstraction layer over Lakebase Postgres tables for security/permissions data",
    version="0.1.0",
    docs_url="/docs",
    redoc_url="/redoc",
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],  # TODO: restrict for production
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

async def get_graphql_context(request: Request) -> dict:
    try:
        tenant = resolve_tenant(request)
    except PermissionError:
        tenant = None  # IsAuthenticated permission class will reject the request
    return {"request": request, "tenant": tenant}


graphql_app = GraphQLRouter(schema, context_getter=get_graphql_context)
app.include_router(graphql_app, prefix="/graphql")


@app.get("/")
async def root():
    return {
        "name": "GraphQL Delta API",
        "version": "0.1.0",
        "graphql_endpoint": "/graphql",
        "graphql_playground": "/graphql",
        "docs": "/docs",
    }


@app.get("/health")
async def health_check():
    try:
        from app.database.connection import test_connection
        db_ok = test_connection()
        return {
            "status": "healthy" if db_ok else "unhealthy",
            "database": "connected" if db_ok else "disconnected",
        }
    except Exception as e:
        return {
            "status": "unhealthy",
            "database": "error",
            "error": str(e),
        }


@app.get("/health/live")
async def liveness():
    return {"status": "live"}


@app.get("/health/ready")
async def readiness():
    try:
        from app.database.connection import test_connection
        if test_connection():
            return {"status": "ready"}
        return {"status": "not ready", "reason": "database connection failed"}
    except Exception as e:
        return {"status": "not ready", "reason": str(e)}


@app.get("/config")
async def show_config():
    settings = get_settings()
    return {
        "lakebase_host": settings.lakebase_host,
        "lakebase_db":   settings.lakebase_db,
        "schema":        settings.lakebase_schema,
        "tables": {
            "gold": {
                "user_backbone":             settings.user_backbone_table,
                "rights_matrix":             settings.rights_matrix_table,
                "company_security_overview": settings.company_security_table,
                "user_rights_context":       settings.user_rights_context_table,
                "right_groups":              settings.right_groups_table,
            },
            "silver_flats": {
                "team_roles_flat":           settings.team_roles_flat_table,
                "roles_with_personas_flat":  settings.roles_with_personas_flat_table,
                "role_rights_flat":          settings.role_rights_flat_table,
                "rightgroup_rights_flat":    settings.rightgroup_rights_flat_table,
                "team_associations_flat":    settings.team_associations_flat_table,
            },
        }
    }


@app.on_event("startup")
async def startup_event():
    logger.info("Starting GraphQL Delta API...")
    settings = get_settings()
    logger.info(f"Lakebase Host:   {settings.lakebase_host}")
    logger.info(f"Lakebase DB:     {settings.lakebase_db}")
    logger.info(f"Lakebase Schema: {settings.lakebase_schema}")
    logger.info(f"Lakebase User:   {settings.lakebase_user}")

    try:
        from app.database.connection import test_connection
        if test_connection():
            logger.info("Database connection successful")
        else:
            logger.warning("Database connection failed")
    except Exception as e:
        logger.error(f"Database connection error: {e}")


@app.on_event("shutdown")
async def shutdown_event():
    logger.info("Shutting down GraphQL Delta API...")


if __name__ == "__main__":
    import uvicorn
    settings = get_settings()

    uvicorn.run(
        "app.main:app",
        host=settings.api_host,
        port=settings.api_port,
        reload=settings.debug,
    )
