"""Add many products from a CSV file. All rows are saved, or none."""
import csv
import io
import re

from pydantic import ValidationError
from sqlalchemy import func, select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from ..core.errors import AppError
from ..core.security import CurrentUser
from ..models import AuditLog, Product, Unit
from ..schemas import ProductIn
from .catalog import category_id_for

COLUMNS = ("sku", "name", "unit", "category", "barcode", "reorder_point", "unit_cost", "space_per_unit")
REQUIRED = ("sku", "name", "unit")
MAX_ROWS = 1000
SHOWN_ERRORS = 10


def _read(text: str) -> list[tuple[int, dict]]:
    """(line number, {column: value}) for every row that is not empty."""
    reader = csv.reader(io.StringIO(text.lstrip("\ufeff"), newline=""))
    try:
        header = [h.strip().lower().replace(" ", "_") for h in next(reader, [])]
        missing = [c for c in REQUIRED if c not in header]
        if missing:
            raise AppError(f"The first line must name the columns. Missing: {', '.join(missing)}", 422)
        unknown = [h for h in header if h and h not in COLUMNS]
        if unknown:
            raise AppError(f"Unknown column: {', '.join(unknown)}. Use the template.", 422)
        rows = [(n, {h: v.strip() for h, v in zip(header, values) if h and v.strip()})
                for n, values in enumerate(reader, start=2)]
    except csv.Error as error:
        raise AppError("This file is not a readable CSV file", 422) from error
    rows = [(n, row) for n, row in rows if row]
    if not rows:
        raise AppError("The file has no products in it", 422)
    if len(rows) > MAX_ROWS:
        raise AppError(f"Import at most {MAX_ROWS} products at a time", 422)
    return rows


def _units(db: Session, org_id: int) -> dict:
    """{code or name, lower case: id}, so a file may say PCS or Piece."""
    units = {}
    for unit in db.execute(select(Unit.id, Unit.code, Unit.name).where(Unit.organization_id == org_id)):
        units[unit.code.lower()] = units[unit.name.lower()] = unit.id
    return units


def _parse_row(row: dict, units: dict) -> ProductIn:
    """One row as a product, or ValueError saying what is wrong with it."""
    unit_id = units.get(row.pop("unit", "").lower())
    if not unit_id:
        raise ValueError(f"unit must be one of {', '.join(sorted({k.upper() for k in units if len(k) <= 3}))}")
    # Spreadsheets turn long barcodes into 8.90123E+12, which silently loses digits.
    if re.fullmatch(r"\d+(\.\d+)?[eE]\+\d+", row.get("barcode", "")):
        raise ValueError("the spreadsheet shortened the barcode. Format that column as text.")
    if not row.get("sku"):  # a file names its own codes; only the form makes them
        raise ValueError("sku: Field required")
    try:
        return ProductIn(unit_id=unit_id, **row)
    except ValidationError as error:
        first = error.errors()[0]
        raise ValueError(f"{first['loc'][-1]}: {first['msg']}") from error


def _check_rows(db: Session, org_id: int, rows) -> tuple[list[ProductIn], list[str]]:
    units = _units(db, org_id)
    skus = set(db.scalars(select(func.upper(Product.sku)).where(Product.organization_id == org_id)))
    barcodes = set(db.scalars(select(Product.barcode).where(Product.organization_id == org_id,
                                                            Product.barcode.is_not(None))))
    found, problems = [], []
    for line, row in rows:
        try:
            product = _parse_row(row, units)
        except ValueError as error:
            problems.append(f"Line {line}: {error}")
            continue
        if product.sku in skus:
            problems.append(f"Line {line}: SKU {product.sku} already exists")
        elif product.barcode and product.barcode in barcodes:
            problems.append(f"Line {line}: barcode {product.barcode} is already used")
        else:
            found.append(product)
        skus.add(product.sku)
        if product.barcode:
            barcodes.add(product.barcode)
    return found, problems


def _save(db: Session, user: CurrentUser, products: list[ProductIn]) -> None:
    categories = {}
    for product in products:
        name = (product.category or "").lower()
        if name and name not in categories:
            categories[name] = category_id_for(db, user.org_id, product.category)
        db.add(Product(organization_id=user.org_id, category_id=categories.get(name),
                       **product.model_dump(exclude={"category"})))
    db.add(AuditLog(organization_id=user.org_id, user_id=user.id, action="product.import", entity_type="product",
                    entity_id=0, new_values={"name": f"{len(products)} products"}))


def import_products(db: Session, user: CurrentUser, text: str) -> dict:
    found, problems = _check_rows(db, user.org_id, _read(text))
    if problems:
        more = len(problems) - SHOWN_ERRORS
        shown = problems[:SHOWN_ERRORS] + ([f"and {more} more"] if more > 0 else [])
        raise AppError("Nothing was imported.\n" + "\n".join(shown), 422)
    try:
        _save(db, user, found)
        db.commit()
    except IntegrityError as error:
        db.rollback()
        raise AppError("A product in this file was just added by someone else. Try again.", 409) from error
    return {"added": len(found)}
