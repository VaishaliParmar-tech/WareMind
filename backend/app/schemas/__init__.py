from datetime import date, datetime
from decimal import Decimal
from typing import Annotated, Literal

from pydantic import BaseModel, ConfigDict, EmailStr, Field, StringConstraints, field_validator

Name = Annotated[str, StringConstraints(strip_whitespace=True, min_length=1, max_length=120)]
Code = Annotated[str, StringConstraints(strip_whitespace=True, to_upper=True, min_length=1, max_length=30)]
Password = Annotated[str, StringConstraints(min_length=8, max_length=72)]
Qty = Annotated[Decimal, Field(gt=0, max_digits=14, decimal_places=4)]
Amount = Annotated[Decimal, Field(ge=0, max_digits=12, decimal_places=4)]


class Orm(BaseModel):
    model_config = ConfigDict(from_attributes=True)


class Register(BaseModel):
    organization_name: Name
    full_name: Name
    email: EmailStr
    password: Password


class Login(BaseModel):
    email: EmailStr
    password: str


class CurrentPassword(BaseModel):
    current_password: str = Field(max_length=72)


class ResetPassword(BaseModel):
    email: EmailStr
    code: str = Field(min_length=1, max_length=40)
    new_password: Password


class ProductImport(BaseModel):
    csv: str = Field(min_length=1, max_length=300_000)


class UserCreate(BaseModel):
    full_name: Name
    email: EmailStr
    password: Password
    role: Literal["Admin", "Manager", "Staff"]


class UserEdit(BaseModel):
    is_active: bool | None = None
    role: Literal["Admin", "Manager", "Staff"] | None = None
    password: Password | None = None


class PasswordChange(BaseModel):
    current_password: str = Field(max_length=72)
    new_password: Password


class WarehouseIn(BaseModel):
    code: Code | None = None  # left out: WH-1, WH-2, ...
    name: Name
    address: str | None = Field(None, max_length=300)
    capacity: Qty | None = None


class LocationIn(BaseModel):
    warehouse_id: int
    code: Code | None = None  # left out: LOC-1, LOC-2, ...
    name: Name
    capacity: Qty | None = None


class ProductIn(BaseModel):
    sku: Code | None = None  # left out: SKU-0001, SKU-0002, ...
    location_id: int | None = None
    name: Name
    unit_id: int
    category: Name | None = None
    barcode: str | None = Field(None, max_length=60)
    reorder_point: Amount = Decimal(0)
    unit_cost: Annotated[Decimal, Field(ge=0, max_digits=12, decimal_places=2)] | None = None

    @field_validator("barcode", "category", mode="before")
    @classmethod
    def blank_is_none(cls, v):
        return v.strip() or None if isinstance(v, str) else v
    space_per_unit: Qty = Decimal(1)  # capacity one unit takes


class Line(BaseModel):
    product_id: int
    quantity: Qty


class _Lines(BaseModel):
    items: list[Line] = Field(min_length=1, max_length=100)

    @field_validator("items")
    @classmethod
    def unique_products(cls, items):
        if len({i.product_id for i in items}) != len(items):
            raise ValueError("Each product can appear only once")
        return items


class StockRequest(_Lines):
    location_id: int
    reason: str | None = Field(None, max_length=300)


class TransferCreate(_Lines):
    from_location_id: int
    to_location_id: int


class ReverseIn(BaseModel):
    reason: Name


class TransactionOut(Orm):
    id: int
    transaction_type: str
    created_at: datetime


class Toggle(BaseModel):
    is_active: bool


class WarehouseEdit(BaseModel):
    code: Code | None = None
    name: Name | None = None
    address: str | None = Field(None, max_length=300)
    capacity: Qty | None = None
    is_active: bool | None = None


class LocationEdit(BaseModel):
    code: Code | None = None
    name: Name | None = None
    capacity: Amount | None = None
    is_active: bool | None = None


class ProductEdit(BaseModel):
    location_id: int | None = None
    name: Name | None = None
    unit_id: int | None = None
    reorder_point: Amount | None = None
    unit_cost: Annotated[Decimal, Field(ge=0, max_digits=12, decimal_places=2)] | None = None
    category: Name | None = None
    barcode: str | None = Field(None, max_length=60)
    is_active: bool | None = None

    @field_validator("barcode", "category", mode="before")
    @classmethod
    def blank_is_none(cls, v):
        return v.strip() or None if isinstance(v, str) else v
    space_per_unit: Qty | None = None


class SupplierIn(BaseModel):
    name: Name
    email: EmailStr | None = None
    phone: str | None = Field(None, max_length=30)


class SupplierEdit(BaseModel):
    name: Name | None = None
    email: EmailStr | None = None
    phone: str | None = Field(None, max_length=30)
    is_active: bool | None = None


class PricedLine(Line):
    unit_price: Amount | None = None


class PurchaseIn(_Lines):
    items: list[PricedLine] = Field(min_length=1, max_length=100)
    supplier_id: int
    warehouse_id: int
    expected_date: date | None = None


class ReceiveLine(BaseModel):
    product_id: int
    quantity: Amount = Decimal(0)  # accepted into stock
    rejected: Amount = Decimal(0)
    reject_reason: str | None = Field(None, max_length=300)


class ReceiveIn(BaseModel):
    location_id: int
    items: list[ReceiveLine] = Field(min_length=1, max_length=100)

    @field_validator("items")
    @classmethod
    def sensible(cls, items):
        if len({i.product_id for i in items}) != len(items):
            raise ValueError("Each product can appear only once")
        if any(not i.quantity and not i.rejected for i in items):
            raise ValueError("Each line needs an accepted or rejected quantity")
        return items


class DispatchIn(BaseModel):
    items: list[Line] | None = Field(None, max_length=100)  # none means everything reserved


class TransferLine(BaseModel):
    product_id: int
    received: Amount = Decimal(0)
    lost: Amount = Decimal(0)


class TransferReceiveIn(BaseModel):
    items: list[TransferLine] | None = Field(None, max_length=100)  # none means everything outstanding


class SalesIn(_Lines):
    items: list[PricedLine] = Field(min_length=1, max_length=100)
    customer_name: Name


class WriteOffIn(_Lines):
    location_id: int
    kind: Literal["damage", "expiry", "loss"]
    reason: Name


class CountIn(BaseModel):
    location_id: int


class CountLine(BaseModel):
    product_id: int
    counted_qty: Amount


class CountSubmit(BaseModel):
    items: list[CountLine] = Field(min_length=1, max_length=500)
