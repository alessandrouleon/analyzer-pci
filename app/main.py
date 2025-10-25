from fastapi import FastAPI
from app.interfaces.routers.routers import api_router

app = FastAPI(
    title="AI Image Analyzer API",
    description="API para análise de placas eletrônicas usando IA (Gemini + OpenCV futuro)",
    version="1.0.0",
)

app.include_router(api_router)

@app.get("/health")
def health_check():
    return {"status": "ok"}

if __name__ == "__main__":
    import uvicorn

    uvicorn.run(app, host="0.0.0.0", port=8000)