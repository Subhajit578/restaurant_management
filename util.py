import json
import sys
from pathlib import Path

import pandas as pd


def convert(xlsx_path):
    """Turn one Excel file into a JSON file next to it."""
    sheets = pd.read_excel(xlsx_path, sheet_name=None)
    data = {name: json.loads(df.to_json(orient="records")) for name, df in sheets.items()}
    json_path = Path(xlsx_path).with_suffix(".json")
    json_path.write_text(json.dumps(data, indent=2, ensure_ascii=False), encoding="utf-8")
    return json_path


def load_menu(json_path):
    """Return the list of menu items from a JSON file."""
    return json.loads(Path(json_path).read_text(encoding="utf-8"))["Menu"]


def search(json_path, name=None, category=None, min_price=None, max_price=None):
    results = []
    for item in load_menu(json_path):
        price = item["Price"]
        if name and name.lower() not in item["Item"].lower():
            continue
        if category and category.lower() != item["Category"].lower():
            continue
        if min_price is not None and (price is None or price < min_price):
            continue
        if max_price is not None and (price is None or price > max_price):
            continue
        results.append(item)
    return results
if __name__ == "__main__":
    
    for f in sys.argv[1:]:
        print("wrote", convert(f))