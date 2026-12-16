from decimal import Decimal

from pydantic import BaseModel, ConfigDict, Field, model_validator


class ProductCreate(BaseModel):

    model_config = ConfigDict(
        extra="forbid",
        str_strip_whitespace=True,
    )

    sku: str = Field(min_length=1, max_length=50)
    name: str = Field(min_length=1, max_length=150)

    price: Decimal = Field(
        gt=0,
        max_digits=12,
        decimal_places=2,
    )


class ProductUpdate(BaseModel):

    model_config = ConfigDict(
        extra="forbid",
        str_strip_whitespace=True,
    )

    name: str | None = Field(
        default=None,
        min_length=1,
        max_length=150,
    )

    price: Decimal | None = Field(
        default=None,
        gt=0,
        max_digits=12,
        decimal_places=2,
    )

    is_active: bool | None = None

    @model_validator(mode="after")
    def validate_update(self):

        if not self.model_fields_set:
            raise ValueError("At least one field must be provided")

        for field in self.model_fields_set:
            if getattr(self, field) is None:
                raise ValueError("Update fields cannot be null")

        return self


class ProductResponse(BaseModel):

    model_config = ConfigDict(from_attributes=True)

    id: int
    sku: str
    name: str
    price: Decimal


class AdminProductResponse(ProductResponse):

    is_active: bool