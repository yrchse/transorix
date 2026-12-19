from fastapi import Request, FastAPI
from fastapi.exceptions import RequestValidationError
from fastapi.responses import JSONResponse

from app.routes.products import router as product_router
from app.routes.inventory import router as inventory_router
from app.routes.auth import router as auth_router
from app.routes.orders import router as orders_router
from app.routes.payments import router as payments_router


app = FastAPI(title="Transorix")
@app.exception_handler(RequestValidationError)
async def validation_exception_handler(
    request: Request,
    exc: RequestValidationError,
) -> JSONResponse:

    safe_fields = {
        "body", "path", "query",
        "email", "password", "role", "product_id"
    }

    errors = [
        {
            "loc": [
                part if part in safe_fields else "<field>"
                for part in error["loc"]
            ],
            "msg": "Invalid input",
            "type": error["type"],
        }
        for error in exc.errors()
    ]

    return JSONResponse(
        status_code=422,
        content={"detail": errors},
    )

app.include_router(product_router)
app.include_router(inventory_router)
app.include_router(auth_router)
app.include_router(orders_router)
app.include_router(payments_router)