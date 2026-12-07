from datetime import datetime, timezone
from pathlib import Path

from sqlmodel import Field, Session, SQLModel, create_engine

DB_PATH = Path(__file__).parent.parent / "restaurant.db"

# To move to NeonDB/Postgres later, only this URL changes
engine = create_engine(
    f"sqlite:///{DB_PATH}",
    connect_args={"check_same_thread": False}, 
)



class Restaurant(SQLModel, table=True):
    key: str = Field(primary_key=True)     
    tax_percent: float


class MenuItem(SQLModel, table=True):
    id: int | None = Field(default=None, primary_key=True)
    restaurant_key: str = Field(foreign_key="restaurant.key", index=True)
    category: str | None = None
    sub_category: str | None = None
    under_subcategory: str | None = None
    item: str = Field(index=True)
    size: str | None = None
    price: float | None = None
    description: str | None = None
    upsell_prompt: str | None = None


class Order(SQLModel, table=True):
    id: int | None = Field(default=None, primary_key=True)
    restaurant_key: str = Field(foreign_key="restaurant.key")
    subtotal: float
    discount: float
    tax: float
    total: float
    created_at: datetime = Field(default_factory=lambda: datetime.now(timezone.utc))


class OrderItem(SQLModel, table=True):
    id: int | None = Field(default=None, primary_key=True)
    order_id: int = Field(foreign_key="order.id", index=True)
    item: str
    price: float          # price at time of purchase, not the current menu price
    quantity: int


# ---------- Connection helpers ----------

def create_tables():
    SQLModel.metadata.create_all(engine)


def get_session():
    """FastAPI dependency: one session per request, closed automatically."""
    with Session(engine) as session:
        yield session