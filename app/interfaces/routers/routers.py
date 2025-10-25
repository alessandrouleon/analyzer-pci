from fastapi import APIRouter
from app.interfaces.controllers import image_controller

api_router = APIRouter()
api_router.include_router(image_controller.router, prefix="/image", tags=["Image Analysis"])
