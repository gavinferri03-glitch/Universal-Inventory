from contextlib import asynccontextmanager

from fastapi import FastAPI

from app.db.session import Base, engine

from app.models import (
    Organization,
    User,
    OrganizationMember,
    Category,
    Product,
    Supplier,
    Branch,
    Stock,
    StockMovement,
)

from app.api.auth import router as auth_router
from app.api.businesses import router as businesses_router
from app.api.members import router as members_router
from app.api.categories import router as categories_router
from app.api.products import router as products_router
from app.api.supplier import router as suppliers_router
from app.api.branches import router as branches_router
from app.api.stock import router as stock_router
from app.api.stock_transfers import router as stock_transfers_router
from app.api.purchases import router as purchases_router
from app.api.sales import router as sales_router
from app.api.reports import router as reports_router


@asynccontextmanager
async def lifespan(app: FastAPI):
    Base.metadata.create_all(bind=engine)
    yield


app = FastAPI(
    title="Universal Inventory API",
    version="0.1.0",
    lifespan=lifespan,
)


app.include_router(auth_router)
app.include_router(businesses_router)
app.include_router(members_router)
app.include_router(categories_router)
app.include_router(products_router)
app.include_router(suppliers_router)
app.include_router(branches_router)
app.include_router(stock_router)
app.include_router(stock_transfers_router)
app.include_router(purchases_router)
app.include_router(sales_router)
app.include_router(reports_router)



@app.get("/")
def root():
    return {
        "app": "Universal Inventory",
        "status": "running",
        "version": "0.1.0",
    }


@app.get("/health")
def health():
    return {"status": "healthy"}