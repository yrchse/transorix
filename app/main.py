from decimal import Decimal

from fastapi import FastAPI

app = FastAPI(title="Transorix")

products = [
    {
        "id": 1,
        "sku": "ELEC-001",
        "name": "Wireless Headphones",
        "description": "Over-ear wireless headphones",
        "category": "Electronics",
        "price": Decimal("79.99"),
        "is_active": True,
    },
    {
        "id": 2,
        "sku": "HOME-001",
        "name": "Ceramic Mug",
        "description": "12-ounce ceramic mug",
        "category": "Home",
        "price": Decimal("12.50"),
        "is_active": True,
    },
    {
        "id": 3,
        "sku": "BOOK-001",
        "name": "Notebook",
        "description": "Hardcover ruled notebook",
        "category": "Stationery",
        "price": Decimal("8.25"),
        "is_active": True,
    },
    {
        "id": 4,
        "sku": "SPORT-001",
        "name": "Water Bottle",
        "description": "Reusable stainless steel water bottle",
        "category": "Sports",
        "price": Decimal("24.00"),
        "is_active": False,
    },
    {
        "id": 5,
        "sku": "TOY-001",
        "name": "Building Blocks",
        "description": "Wooden building block set",
        "category": "Toys",
        "price": Decimal("34.95"),
        "is_active": True,
    },
]


@app.get("/health")
def health_check():
    return {"service": "transorix", "status": "healthy"}


@app.get("/products")
def get_products():
    return products
