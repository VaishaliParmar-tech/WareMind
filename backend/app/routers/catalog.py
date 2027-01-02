from fastapi import APIRouter, Depends
from sqlalchemy import select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from ..core.database import get_db
from ..core.query import Page, Search, Size, matches, paged
from ..core.errors import AppError, not_found
from ..core.security import require
from ..models import Category, Location, Product, Supplier, Unit, Warehouse
from ..services import catalog as rules
from ..services import imports
from ..schemas import LocationEdit, LocationIn, ProductEdit, ProductImport, ProductIn, WarehouseEdit, WarehouseIn

router = APIRouter(prefix="/api", tags=["catalog"])
view, manage = require("stock.view"), require("catalog.manage")


def save(db: Session, row, duplicate: str, user_id: int):
    db.add(row)
    try:
        db.flush()
        rules.audit(db, row.organization_id, user_id, "create", row, None)
        db.commit()
    except IntegrityError as error:
        db.rollback()
        raise AppError(duplicate, 409) from error
    return {"id": row.id}


@router.get("/lookups")
def lookups(user=Depends(view), db: Session = Depends(get_db)):
    """Everything the forms need, in one request. The browser caches it."""
    def rows(*cols, model, order):
        q = select(*cols).where(model.organization_id == user.org_id).order_by(order)
        return [dict(r) for r in db.execute(q).mappings()]

    return {
        "warehouses": rows(Warehouse.id, Warehouse.code, Warehouse.name, Warehouse.address, Warehouse.capacity, Warehouse.is_default,
                           Warehouse.is_active, model=Warehouse, order=Warehouse.name),
        "locations": rows(Location.id, Location.warehouse_id, Location.code, Location.name, Location.capacity, Location.is_main, Location.is_active,
                          model=Location, order=Location.name),
        "units": rows(Unit.id, Unit.code, Unit.name, model=Unit, order=Unit.name),
        "products": rows(Product.id, Product.sku, Product.name, Product.barcode, Product.unit_cost, Product.location_id, Product.is_active, model=Product, order=Product.name),
        "categories": rows(Category.id, Category.name, model=Category, order=Category.name),
        "suppliers": rows(Supplier.id, Supplier.name, Supplier.is_active, model=Supplier, order=Supplier.name),
    }


@router.post("/warehouses", status_code=201)
def create_warehouse(body: WarehouseIn, user=Depends(manage), db: Session = Depends(get_db)):
    return rules.create_warehouse(db, user, body)


@router.post("/locations", status_code=201)
def create_location(body: LocationIn, user=Depends(manage), db: Session = Depends(get_db)):
    return rules.create_location(db, user, body)


@router.get("/products")
def list_products(search: str = Search, category_id: int | None = None, active: bool | None = None,
                  page: int = Page,
                  size: int = Size, user=Depends(view), db: Session = Depends(get_db)):
    q = (select(Product.id, Product.sku, Product.name, Product.barcode, Product.reorder_point, Product.unit_cost, Product.space_per_unit,
                Product.is_active, Product.unit_id,
                Unit.code.label("unit"), Category.name.label("category"))
         .join(Unit, Unit.id == Product.unit_id).outerjoin(Category, Category.id == Product.category_id)
         .where(Product.organization_id == user.org_id))
    if search:
        q = q.where(matches(search, Product.name, Product.sku, Product.barcode))
    if category_id:
        q = q.where(Product.category_id == category_id)
    if active is not None:
        q = q.where(Product.is_active == active)
    return paged(db, q, (Product.name, Product.id), page, size)


@router.get("/products/next-sku")
def next_sku(user=Depends(manage), db: Session = Depends(get_db)):
    """Shown on the add form. The real one is taken when the product is saved."""
    return {"sku": rules.next_code(db, Product, "SKU-", Product.organization_id == user.org_id,
                                   column=Product.sku, width=4)}


@router.get("/products/{item_id}")
def get_product(item_id: int, user=Depends(view), db: Session = Depends(get_db)):
    row = db.execute(
        select(Product.id, Product.sku, Product.name, Product.barcode, Product.reorder_point, Product.unit_cost,
               Product.space_per_unit, Product.unit_id, Product.location_id, Category.name.label("category"))
        .outerjoin(Category, Category.id == Product.category_id)
        .where(Product.organization_id == user.org_id, Product.id == item_id)).mappings().first()
    if not row:
        raise not_found("Product")
    return dict(row)


@router.post("/products", status_code=201)
def create_product(body: ProductIn, user=Depends(manage), db: Session = Depends(get_db)):
    if not db.scalar(select(Unit.id).where(Unit.organization_id == user.org_id, Unit.id == body.unit_id)):
        raise not_found("Unit")
    category_id = rules.category_id_for(db, user.org_id, body.category)
    rules.check_location(db, user.org_id, body.location_id)
    sku = body.sku or rules.next_code(db, Product, "SKU-", Product.organization_id == user.org_id,
                                      column=Product.sku, width=4)
    product = Product(organization_id=user.org_id, category_id=category_id, sku=sku,
                      **body.model_dump(exclude={"category", "sku"}))
    return save(db, product, "A product with this SKU or barcode exists", user.id)


@router.post("/products/import", status_code=201)
def import_products(body: ProductImport, user=Depends(manage), db: Session = Depends(get_db)):
    return imports.import_products(db, user, body.csv)


@router.patch("/warehouses/{item_id}")
def edit_warehouse(item_id: int, body: WarehouseEdit, user=Depends(manage), db: Session = Depends(get_db)):
    return rules.edit_warehouse(db, user, item_id, body.model_dump(exclude_unset=True))


@router.patch("/locations/{item_id}")
def edit_location(item_id: int, body: LocationEdit, user=Depends(manage), db: Session = Depends(get_db)):
    return rules.edit_location(db, user, item_id, body.model_dump(exclude_unset=True))


@router.patch("/products/{item_id}")
def edit_product(item_id: int, body: ProductEdit, user=Depends(manage), db: Session = Depends(get_db)):
    return rules.edit_product(db, user, item_id, body.model_dump(exclude_unset=True))


@router.delete("/warehouses/{item_id}")
def delete_warehouse(item_id: int, user=Depends(manage), db: Session = Depends(get_db)):
    return rules.delete(db, user, Warehouse, item_id, "warehouse")


@router.delete("/locations/{item_id}")
def delete_location(item_id: int, user=Depends(manage), db: Session = Depends(get_db)):
    return rules.delete(db, user, Location, item_id, "location")


@router.delete("/products/{item_id}")
def delete_product(item_id: int, user=Depends(manage), db: Session = Depends(get_db)):
    return rules.delete(db, user, Product, item_id, "product")
