from fastapi import Depends, FastAPI, Query
from fastapi.responses import JSONResponse
from pydantic import BaseModel, Field
from sqlmodel import Session, select

from app.cart import Cart
from app.errors import InvalidRequestError, NotFoundError
from app.schema import MenuItem, Order, OrderItem, Restaurant, get_session

carts = {}

app = FastAPI(
    title="Restaurant Ordering API",
    version="1.0.0",
    description="""
Search restaurant menus, build a cart, and check out.

**Restaurants:** `mexican`, `pizza`, `hyderabad` (any letter case)

**Typical flow:**
1. `GET /{restaurant}/menu` – find items
2. `POST /cart/{cart_id}/{restaurant}/add` – add items to a cart
3. `GET /cart/{cart_id}/total` – see subtotal, discount, tax and total
4. `POST /cart/{cart_id}/checkout` – save the order
5. `GET /orders/{order_id}` – view the saved order

**Business rules:** one restaurant per cart · discount is applied before tax ·
prices are saved with the order at checkout.
""",
    openapi_tags=[
        {"name": "Menu", "description": "Browse and search menus."},
        {"name": "Cart", "description": "Build an order before checkout. Carts are kept in memory."},
        {"name": "Orders", "description": "Checkout and saved orders (stored in SQLite)."},
    ],
)

NOT_FOUND = {404: {"description": "Restaurant, cart, item or order not found"}}
BAD_REQUEST = {400: {"description": "Request breaks a business rule (e.g. empty cart, bad discount)"}}


@app.exception_handler(NotFoundError)
def not_found(request, exc):
    return JSONResponse(status_code=404, content={"detail": str(exc)})


@app.exception_handler(InvalidRequestError)
def invalid_request(request, exc):
    return JSONResponse(status_code=400, content={"detail": str(exc)})


def get_restaurant(session, key):
    restaurant = session.get(Restaurant, key.lower())
    if restaurant is None:
        keys = session.exec(select(Restaurant.key)).all()
        raise NotFoundError(f"Unknown restaurant. Choose from: {keys}")
    return restaurant


def get_cart(cart_id):
    if cart_id not in carts:
        raise NotFoundError("Cart not found")
    return carts[cart_id]


class AddItem(BaseModel):
    item: str = Field(description="Exact item name from the menu (any case)", examples=["Chicken 65"])
    quantity: int = Field(1, ge=1, le=50, description="How many to add (1–50)", examples=[2])


DISCOUNT = Query(0, ge=0, le=100, description="Discount in percent, applied before tax", examples=[10])


@app.get("/{restaurant}/menu", tags=["Menu"], summary="Search a restaurant's menu", responses=NOT_FOUND)
def search_menu(
    restaurant: str,
    name: str | None = Query(None, description="Part of the item name, any case", examples=["chicken"]),
    category: str | None = Query(None, description="Exact category, any case", examples=["Appetizers"]),
    min_price: float | None = Query(None, ge=0, description="Minimum price in $"),
    max_price: float | None = Query(None, ge=0, description="Maximum price in $"),
    session: Session = Depends(get_session),
):
    """
    Returns menu items matching **all** the filters given.
    Leave every filter empty to get the full menu.
    """
    r = get_restaurant(session, restaurant)
    query = select(MenuItem).where(MenuItem.restaurant_key == r.key)
    if name:
        query = query.where(MenuItem.item.ilike(f"%{name}%"))
    if category:
        query = query.where(MenuItem.category.ilike(category))
    if min_price is not None:
        query = query.where(MenuItem.price >= min_price)
    if max_price is not None:
        query = query.where(MenuItem.price <= max_price)
    return session.exec(query).all()


@app.post("/cart/{cart_id}/{restaurant}/add", tags=["Cart"], summary="Add an item to a cart",
          responses={**NOT_FOUND, **BAD_REQUEST})
def add_to_cart(cart_id: str, restaurant: str, body: AddItem, session: Session = Depends(get_session)):
    """
    Creates the cart on first use. Adding an item that is already in the cart
    increases its quantity. A cart can only hold items from one restaurant.
    """
    r = get_restaurant(session, restaurant)
    cart = carts.get(cart_id) or Cart(r)
    if cart.restaurant_key != r.key:
        raise InvalidRequestError(f"This cart is for {cart.restaurant_key}; one restaurant per cart")
    cart.add(session, body.item, body.quantity)
    carts[cart_id] = cart  # saved only after a successful add
    return cart.to_dict(session)


@app.get("/cart/{cart_id}", tags=["Cart"], summary="View a cart", responses=NOT_FOUND)
def view_cart(cart_id: str, session: Session = Depends(get_session)):
    """Lists the items with their current menu prices."""
    return get_cart(cart_id).to_dict(session)


@app.get("/cart/{cart_id}/total", tags=["Cart"], summary="Calculate the cart total",
         responses={**NOT_FOUND, **BAD_REQUEST})
def cart_total(cart_id: str, discount_percent: float = DISCOUNT, session: Session = Depends(get_session)):
    """
    **total = subtotal − discount + tax**, where tax is charged on the discounted amount.
    Amounts are rounded to the cent.
    """
    cart = get_cart(cart_id)
    return {**cart.to_dict(session), **cart.totals(session, discount_percent)}


@app.delete("/cart/{cart_id}/{item}", tags=["Cart"], summary="Remove an item from a cart", responses=NOT_FOUND)
def remove_from_cart(cart_id: str, item: str, session: Session = Depends(get_session)):
    cart = get_cart(cart_id)
    cart.remove(item)
    return cart.to_dict(session)


@app.delete("/cart/{cart_id}", tags=["Cart"], summary="Empty and delete a cart")
def clear_cart(cart_id: str):
    carts.pop(cart_id, None)
    return {"detail": "Cart cleared"}


@app.post("/cart/{cart_id}/checkout", tags=["Orders"], summary="Check out a cart",
          responses={**NOT_FOUND, **BAD_REQUEST})
def checkout(cart_id: str, discount_percent: float = DISCOUNT, session: Session = Depends(get_session)):
    """
    Saves the cart as an order in one transaction, then deletes the cart.
    If anything fails, nothing is saved and the cart is kept.
    """
    order = get_cart(cart_id).checkout(session, discount_percent)
    del carts[cart_id]  # cart is emptied only after the order is saved
    return order


@app.get("/orders/{order_id}", tags=["Orders"], summary="View a saved order", responses=NOT_FOUND)
def get_order(order_id: int, session: Session = Depends(get_session)):
    """Returns the order totals and its items, with the prices paid at checkout."""
    order = session.get(Order, order_id)
    if order is None:
        raise NotFoundError("Order not found")
    items = session.exec(select(OrderItem).where(OrderItem.order_id == order_id)).all()
    return {"order": order, "items": items}