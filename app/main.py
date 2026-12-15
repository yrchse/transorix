from fastapi import FastAPI

from app.routes.products import router as product_router
from app.routes.inventory import router as inventory_router
from app.routes.auth import router as auth_router

app = FastAPI(title="Transorix")


@app.get("/health")
def health_check():
    return {
        "service": "transorix",
        "status": "healthy",
    }


app.include_router(product_router)
app.include_router(inventory_router)
app.include_router(auth_router)