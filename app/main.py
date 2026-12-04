from fastapi import FastAPI

from app.routes.products import router as product_router


app = FastAPI(title="Transorix")


@app.get("/health")
def health_check():
    return {
        "service": "transorix",
        "status": "healthy",
    }


app.include_router(product_router)