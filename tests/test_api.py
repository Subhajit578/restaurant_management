from fastapi.testclient import TestClient
from app.main import app

c = TestClient(app)

assert len(c.get("/mexican/menu", params={"name": "TACO"}).json()) > 0
assert c.get("/Mexican/menu").status_code == 200
assert c.get("/nope/menu").status_code == 404
assert all(i["price"] <= 10 for i in c.get("/mexican/menu", params={"max_price": 10}).json())

assert c.post("/cart/a1/mexican/add", json={"item": "carnitas tacos", "quantity": 2}).status_code == 200
c.post("/cart/a1/mexican/add", json={"item": "Chips & Salsa"})
assert c.post("/cart/a1/mexican/add", json={"item": "Pizza"}).status_code == 404
assert c.post("/cart/a1/pizza/add", json={"item": "Cheese Pizza"}).status_code == 400
assert c.post("/cart/a1/mexican/add", json={"item": "x", "quantity": 0}).status_code == 422

t = c.get("/cart/a1/total", params={"discount_percent": 10}).json()
assert (t["subtotal"], t["discount"], t["tax"], t["total"]) == (31.0, 3.1, 1.85, 29.75), t
assert c.get("/cart/a1/total", params={"discount_percent": 150}).status_code == 400

# checkout with a bad discount must not save an order or lose the cart
assert c.post("/cart/a1/checkout", params={"discount_percent": 150}).status_code == 400
assert c.get("/cart/a1").status_code == 200

o = c.post("/cart/a1/checkout", params={"discount_percent": 10}).json()
assert o["total"] == 29.75, o
assert c.get("/cart/a1").status_code == 404  # cart gone after checkout
saved = c.get(f"/orders/{o['id']}").json()
assert len(saved["items"]) == 2 and saved["order"]["total"] == 29.75
assert c.get("/orders/999999").status_code == 404

c.post("/cart/b2/mexican/add", json={"item": "Nope"})
assert c.get("/cart/b2").status_code == 404
assert c.post("/cart/empty/checkout").status_code == 404
print("all API checks passed")