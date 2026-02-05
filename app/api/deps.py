"""
Shared dependencies for API routes.
"""

from app.core.database import get_session
from app.core.auth import get_current_user, CurrentUser

# Re-export for convenience
__all__ = ["get_session", "get_current_user", "CurrentUser"]
