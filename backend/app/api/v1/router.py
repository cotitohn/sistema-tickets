from fastapi import APIRouter

from app.api.v1.attachments import router as attachments_router
from app.api.v1.auth import router as auth_router
from app.api.v1.comments import router as comments_router
from app.api.v1.tickets import router as tickets_router
from app.api.v1.users import router as users_router

router = APIRouter()
router.include_router(auth_router)
router.include_router(users_router)
router.include_router(tickets_router)
router.include_router(comments_router)
router.include_router(attachments_router)
