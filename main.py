from fastapi import FastAPI
import util
app = FastAPI()

@app.get("/")
def home():
    return {"message": "Hello, world!"}

@app.get("/hello/{name}")
def say_hello(name: str):
    return {"message": f"Hello, {name}!"}

MENUS = {
    "mexican":   "/Users/subhajit/Projects/restaurant_management/Data/Mexican_Restaurant_Menu_Draft.json",
    "pizza":     "/Users/subhajit/Projects/restaurant_management/Data/Village_Maria_Pizza_Bot_Menu_Final.json",
    "hyderabad": "/Users/subhajit/Projects/restaurant_management/Data/Hyderabad_Spice_Menu_updated_v2.json",
}


@app.get("/{restaurant}/menu")
def search_menu(restaurant: str, name: str | None = None, category: str | None = None,
                min_price: float | None = None, max_price: float | None = None):
    if restaurant not in MENUS:
        raise HTTPException(404, f"Unknown restaurant. Choose from: {list(MENUS)}")
    return util.search(MENUS[restaurant], name, category, min_price, max_price)


