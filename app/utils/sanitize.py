import re
from typing import Tuple
import pandas as pd

def slugify(s: str) -> str:
    if s is None:
        return ""
    s = str(s).strip()
    s = re.sub(r"\s+", "_", s)
    s = re.sub(r"[^\w_]", "", s)
    s = s.lower()
    return s or ""

def sanitize_columns(df: pd.DataFrame) -> Tuple[dict, pd.DataFrame]:
    """
    Rename columns to safe SQL-friendly names.
    Returns mapping: new_name -> original_name, and modified df.
    """
    orig = list(df.columns)
    new_cols = []
    seen = {}
    mapping = {}
    for i, c in enumerate(orig):
        base = slugify(c) or f"col_{i+1}"
        name = base
        j = 1
        while name in seen:
            j += 1
            name = f"{base}_{j}"
        seen[name] = True
        mapping[name] = c
        new_cols.append(name)
    df = df.copy()
    df.columns = new_cols
    return mapping, df
