"""Load the JSON menus into the database. Safe to re-run: replaces each restaurant's menu."""
import json
from pathlib import Path

from sqlmodel import Session, delete

from app.schema import MenuItem, Restaurant, create_tables, engine

DATA = Path(__file__).parent.parent / "Data"

RESTAURANTS = {
    "mexican":   ("Mexican_Restaurant_Menu_Draft.json", 6.625),
    "pizza":     ("Village_Maria_Pizza_Bot_Menu_Final.json", 6.625),
    "hyderabad": ("Hyderabad_Spice_Menu_updated_v2.json", 6.625),
}


def seed():
    create_tables()
    with Session(engine) as session:
        for key, (filename, tax) in RESTAURANTS.items():
            session.merge(Restaurant(key=key, tax_percent=tax))
            session.exec(delete(MenuItem).where(MenuItem.restaurant_key == key))
            rows = json.loads((DATA / filename).read_text(encoding="utf-8"))["Menu"]
            for r in rows:
                if not r.get("Item"):
                    continue  # skip blank rows
                session.add(MenuItem(
                    restaurant_key=key,
                    category=r.get("Category"),
                    sub_category=r.get("Sub category"),
                    under_subcategory=r.get("under subcategory"),
                    item=r["Item"],
                    size=r.get("Size/Option"),
                    price=r.get("Price"),
                    description=r.get("Description"),
                    upsell_prompt=r.get("upsell_prompt") or r.get("Upsell Prompt"),
                ))
            print(f"{key}: {len(rows)} items")
        session.commit()  # all-or-nothing: a failure leaves the old data intact


if __name__ == "__main__":
    seed()