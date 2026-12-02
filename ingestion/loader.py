"""
ingestion/loader.py
===================
Module 1 — Log Ingestion

Reads CSV or JSON log files and returns a raw pandas DataFrame.
Also accepts an uploaded file object (Streamlit UploadedFile).

Key ideas for students:
- We never modify the raw data here; we just load it.
- Every row gets a unique raw_id so we can trace it later.
- We record the source filename so we know where each row came from.
"""

import io
import uuid
import pandas as pd
from pathlib import Path


def load_file(source, source_name: str = "") -> pd.DataFrame:
    """
    Load a CSV or JSON file into a DataFrame.

    Parameters
    ----------
    source      : file path (str/Path) or file-like object (Streamlit upload)
    source_name : label to attach to every row (e.g. "authentication")

    Returns
    -------
    pd.DataFrame with extra columns:
        raw_id      – unique ID per row
        source_file – which file this row came from
        _raw_row    – original row as a dict string (for audit trail)
    """
    # ── read ──────────────────────────────────────────────────────────────────
    if isinstance(source, (str, Path)):
        path = Path(source)
        if not path.exists():
            raise FileNotFoundError(f"File not found: {path}")
        suffix = path.suffix.lower()
        if suffix == ".csv":
            df = pd.read_csv(path, dtype=str, keep_default_na=False)
        elif suffix == ".json":
            df = pd.read_json(path, dtype=str)
        else:
            raise ValueError(f"Unsupported file type: {suffix}")
        name = source_name or path.stem
    else:
        # Streamlit UploadedFile or any file-like object
        raw_bytes = source.read()
        fname = getattr(source, "name", source_name or "upload")
        suffix = Path(fname).suffix.lower()
        if suffix == ".csv":
            df = pd.read_csv(io.BytesIO(raw_bytes), dtype=str, keep_default_na=False)
        elif suffix == ".json":
            df = pd.read_json(io.BytesIO(raw_bytes), dtype=str)
        else:
            raise ValueError(f"Unsupported file type: {suffix}")
        name = source_name or Path(fname).stem

    # ── annotate ──────────────────────────────────────────────────────────────
    df["raw_id"]      = [str(uuid.uuid4()) for _ in range(len(df))]
    df["source_file"] = name
    df["_raw_row"]    = df.drop(columns=["raw_id", "source_file"]).to_dict("records")
    df["_raw_row"]    = df["_raw_row"].astype(str)

    return df


def load_all_from_dir(directory: str = "datasets") -> dict[str, pd.DataFrame]:
    """
    Convenience: load all three standard CSVs from a directory.
    Returns a dict keyed by source name.
    """
    sources = {
        "authentication": "authentication.csv",
        "firewall":        "firewall.csv",
        "application":     "application.csv",
    }
    result = {}
    for name, filename in sources.items():
        path = Path(directory) / filename
        if path.exists():
            result[name] = load_file(path, source_name=name)
    return result
