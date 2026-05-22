from strawberry.permission import BasePermission
from strawberry.types import Info
from typing import Any


class IsAuthenticated(BasePermission):
    """Rejects requests with no valid X-Tenant-ID header."""
    message = "Authentication required. Provide a valid X-Tenant-ID header."

    def has_permission(self, source: Any, info: Info, **kwargs) -> bool:
        return info.context.get("tenant") is not None


class IsInternalTenant(BasePermission):
    """Restricts a resolver to internal org tenants only."""
    message = "This query requires internal access."

    def has_permission(self, source: Any, info: Info, **kwargs) -> bool:
        tenant = info.context.get("tenant")
        return tenant is not None and tenant.is_internal
