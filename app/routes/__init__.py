from app.routes.web_home import router as home_router
from app.routes.web_auth import router as auth_router
from app.routes.web_customer import router as customer_router
from app.routes.web_provider import router as provider_router
from app.routes.web_admin import router as admin_router
from app.routes.api_v1 import router as api_router

__all__ = [
    "home_router",
    "auth_router",
    "customer_router",
    "provider_router",
    "admin_router",
    "api_router",
]
