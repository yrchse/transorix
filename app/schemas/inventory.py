from pydantic import BaseModel, ConfigDict


class InventoryResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    product_id: int
    available_quantity: int
    reserved_quantity: int