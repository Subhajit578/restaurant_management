import json
import sys
from pathlib import Path

import pandas as pd


def convert(xlsx_path):
    sheets = pd.read_excel(xlsx_path, sheet_name=None)
    out = {}
    for name, df in sheets.items():
        df = df.dropna(how="all")   
        df.columns = [str(c).strip() for c in df.columns]
        if list(df.columns) == ["Field", "Value"]:
            out[name] = dict(zip(df["Field"], df["Value"]))
        else:
            out[name] = json.loads(df.to_json(orient="records"))
    json_path = Path(xlsx_path).with_suffix(".json")    
    json_path.write_text(json.dumps(out, indent=2, ensure_ascii=False), encoding="utf-8")
    return json_path


def convert_paths(paths):
    for p in map(Path, paths):
        if not p.exists():
            print("not found:", p)
            continue
        files = sorted(p.glob("*.xlsx")) if p.is_dir() else [p]
        for f in files:
            if f.name.startswith("~$"):  # skip Excel's temporary lock files
                continue
            print("wrote", convert(f))


if __name__ == "__main__":
    convert_paths(sys.argv[1:])