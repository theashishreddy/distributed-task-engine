from app.routers.auth import router as auth_router
from app.routers.tasks import router as tasks_router
from app.routers.metrics import router as metrics_router
from app.routers.websockets import router as websockets_router

__all__ = ["auth_router", "tasks_router", "metrics_router", "websockets_router"]
