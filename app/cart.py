from sqlmodel import Session, select

from app.errors import InvalidRequestError, NotFoundError
from app.pricing import calculate_total
from app.schema import MenuItem, Order, OrderItem, Restaurant


def find_item(session: Session, restaurant_key, item_name):
    return session.exec(
        select(MenuItem)
        .where(MenuItem.restaurant_key == restaurant_key)
        .where(MenuItem.item.ilike(item_name))  # case-insensitive exact match
    ).first()


class Cart:
    def __init__(self, restaurant: Restaurant):
        self.restaurant_key = restaurant.key
        self.tax_percent = restaurant.tax_percent
        self.items = {}  # {"Chicken 65": 2}

    def add(self, session, item_name, quantity=1):
        item = find_item(session, self.restaurant_key, item_name)
        if item is None:
            raise NotFoundError(f"'{item_name}' is not on the {self.restaurant_key} menu")
        if item.price is None:
            raise InvalidRequestError(f"'{item_name}' has no price yet")
        self.items[item.item] = self.items.get(item.item, 0) + quantity

    def remove(self, item_name):
        match = next((n for n in self.items if n.lower() == item_name.lower()), None)
        if match is None:
            raise NotFoundError(f"'{item_name}' is not in the cart")
        del self.items[match]

    def lines(self, session):
        result = []
        for name, qty in self.items.items():
            item = find_item(session, self.restaurant_key, name)
            if item is None:
                raise InvalidRequestError(f"'{name}' was removed from the menu")
            result.append({"item": name, "price": item.price, "quantity": qty})
        return result

    def totals(self, session, discount_percent=0):
        if not self.items:
            raise InvalidRequestError("Cart is empty")
        return calculate_total(self.lines(session), self.tax_percent, discount_percent)

    def checkout(self, session, discount_percent=0):
        """Save the cart as an Order + OrderItems in one transaction."""
        lines = self.lines(session)
        totals = self.totals(session, discount_percent)
        order = Order(restaurant_key=self.restaurant_key, **totals)
        session.add(order)
        session.flush()  # assigns order.id
        for line in lines:
            session.add(OrderItem(order_id=order.id, **line))
        session.commit()
        session.refresh(order)
        return order

    def to_dict(self, session):
        return {"restaurant": self.restaurant_key, "items": self.lines(session)}