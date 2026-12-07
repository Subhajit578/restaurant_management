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


if __name__ == "__main__":
    # python scripts/converter.py Data/file1.xlsx Data/file2.xlsx
    for f in sys.argv[1:]:
        print("wrote", convert(f))