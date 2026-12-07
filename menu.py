import json
from pathlib import Path


class Menu:
    def __init__(self, items):
        self.items = items

    @classmethod
    def from_json(cls, path):
        data = json.loads(Path(path).read_text(encoding="utf-8"))
        return cls(data["Menu"])

    def search(self, name=None, category=None, min_price=None, max_price=None):
        results = []
        for item in self.items:
            price = item["Price"]
            if name and name.lower() not in str(item["Item"]).lower():
                continue
            if category and category.lower() != str(item["Category"]).lower():
                continue
            if min_price is not None and (price is None or price < min_price):
                continue
            if max_price is not None and (price is None or price > max_price):
                continue
            results.append(item)
        return results

    def find(self, item_name):
        """Return the item with this exact name (any case), or None."""
        for item in self.items:
            if str(item["Item"]).lower() == item_name.lower():
                return item
        return None


class Restaurant:
    def __init__(self, key, menu, tax_percent):
        self.key = key
        self.menu = menu
        self.tax_percent = tax_percent