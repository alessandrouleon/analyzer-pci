from fastapi import APIRouter, UploadFile, File, HTTPException
from app.usecases.analyze_image_usecase import AnalyzeImageUseCase

router = APIRouter()

@router.post("/analyze")
async def analyze_image(file: UploadFile = File(...)):
    try:
        usecase = AnalyzeImageUseCase()
        result = await usecase.execute(file)
        return result
    except Exception as e:
        raise HTTPException(status_code=400, detail=str(e))
