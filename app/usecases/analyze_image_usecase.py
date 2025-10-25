import os
from fastapi import UploadFile
from app.infrastructure.gemini_service import GeminiService
from app.core.config import settings

class AnalyzeImageUseCase:
    def __init__(self):
        self.gemini = GeminiService()

    async def execute(self, file: UploadFile) -> dict:
        if not file.filename:
            raise ValueError("Nenhum arquivo enviado")

        os.makedirs(settings.UPLOAD_DIR, exist_ok=True)
        image_path = os.path.join(settings.UPLOAD_DIR, file.filename)

        with open(image_path, "wb") as f:
            f.write(await file.read())

        result = self.gemini.analyze_image(image_path)
        return result
