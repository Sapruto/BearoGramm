from fastapi import APIRouter
from src.modules.messages.extra_data.types.poll.poll_router import poll_router


extra_data_router = APIRouter()

extra_data_router.include_router(poll_router)
