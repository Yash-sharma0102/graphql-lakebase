from dataclasses import dataclass
from typing import Optional
from fastapi import Request
import logging

logger = logging.getLogger(__name__)

# Queries that expose cross-company structural or aggregate data.
# External company tenants are blocked from these.
INTERNAL_ONLY_QUERIES = {
    "team_roles",
    "role_rights",
    "team_associations",
    "roles_with_personas",
    "stats",
    "backbone_stats",
    "user_rights_context_stats",
    "rights_matrix",
}

# Tenant registry — maps tenant_id to access config.
# Add external company tenants here; in production, load from a Delta table or secrets store.
#
# Format:
#   "tenant_id": {
#       "company_ref": "<company_id or company_name in your data>",
#       "is_internal": False,
#   }
#
# Internal devs use is_internal=True and have no company_ref restriction.
TENANT_REGISTRY: dict = {
    "internal": {
        "company_ref": None,
        "is_internal": True,
    },
    # Example external company tenant:
    # "acme_corp": {
    #     "company_ref": "ACME_001",
    #     "is_internal": False,
    # },
}


@dataclass
class TenantContext:
    tenant_id: str
    company_ref: Optional[str]  # None only for internal tenants
    is_internal: bool

    def can_access(self, resolver_name: str) -> bool:
        """Returns False for external tenants attempting internal-only resolvers."""
        if self.is_internal:
            return True
        return resolver_name not in INTERNAL_ONLY_QUERIES

    def effective_company_ref(self, requested_ref: Optional[str]) -> Optional[str]:
        """
        External tenants are always scoped to their own company_ref.
        The caller's requested_ref is ignored to prevent cross-tenant data access.
        Internal tenants pass through the requested_ref unchanged.
        """
        if self.is_internal:
            return requested_ref
        return self.company_ref


def resolve_tenant(request: Request) -> TenantContext:
    """Extract and validate tenant from the X-Tenant-ID request header."""
    tenant_id = request.headers.get("X-Tenant-ID")
    if not tenant_id:
        raise PermissionError("Missing X-Tenant-ID header")

    config = TENANT_REGISTRY.get(tenant_id)
    if not config:
        raise PermissionError(f"Unknown tenant: {tenant_id!r}")

    return TenantContext(
        tenant_id=tenant_id,
        company_ref=config.get("company_ref"),
        is_internal=config["is_internal"],
    )
