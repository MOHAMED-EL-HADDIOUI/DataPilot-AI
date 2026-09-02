import pandas as pd
import io, re, os, uuid, json
from typing import Tuple, Dict, Any
import chardet
from app.services.analytics_engine import profile_dataframe
from app.services.sql_security import sanitize_table_name

MAX_ROWS = 500000

def detect_encoding(raw: bytes) -> str:
    try:
        r = chardet.detect(raw)
        return r.get("encoding") or "utf-8"
    except:
        return "utf-8"

def load_dataframe(file_bytes: bytes, filename: str) -> pd.DataFrame:
    ext = filename.split(".")[-1].lower()
    if ext == "csv":
        enc = detect_encoding(file_bytes[:10000])
        # detect delimiter
        sample = file_bytes[:5000].decode(enc, errors="ignore")
        delimiter = ","
        for d in [",",";","\t","|"]:
            if sample.count(d) > sample.count(delimiter):
                delimiter = d
        # handle empty
        if not sample.strip():
            raise ValueError("Empty file")
        df = pd.read_csv(io.BytesIO(file_bytes), encoding=enc, delimiter=delimiter, nrows=MAX_ROWS)
    elif ext in ("xlsx","xls"):
        df = pd.read_excel(io.BytesIO(file_bytes), nrows=MAX_ROWS)
    elif ext == "json":
        text = file_bytes.decode("utf-8", errors="ignore")
        data = json.loads(text)
        if isinstance(data, list):
            df = pd.DataFrame(data)
        elif isinstance(data, dict):
            # try to find list inside
            for v in data.values():
                if isinstance(v, list) and len(v)>0 and isinstance(v[0], dict):
                    df = pd.DataFrame(v)
                    break
            else:
                df = pd.DataFrame([data])
        else:
            raise ValueError("Unsupported JSON structure")
    else:
        raise ValueError(f"Unsupported file type: {ext}")
    if df.empty:
        raise ValueError("No data found in file")
    # sanitize column names
    orig_cols = list(df.columns)
    df.columns = [sanitize_column(c) for c in df.columns]
    # Handle empty column names after sanitization
    for i, c in enumerate(df.columns):
        if not c or c.strip() == "":
            df.columns.values[i] = f"col_{i}"
    # Deduplicate columns that collide after sanitization
    seen = {}
    new_cols = []
    for c in df.columns:
        if c in seen:
            seen[c] += 1
            new_cols.append(f"{c}_{seen[c]}")
        else:
            seen[c] = 0
            new_cols.append(c)
    df.columns = new_cols
    # Handle invalid column names (already sanitized) and very long
    # Detect duplicate handling already done
    # Sanitize values for formula injection and validate
    df = sanitize_dataframe_for_storage(df)
    # truncate if too large
    if len(df) > MAX_ROWS:
        df = df.head(MAX_ROWS)
    # Check for empty columns (all null)
    # Don't fail but profile will capture 100% null
    return df

def sanitize_column(name: str) -> str:
    name = str(name).strip()
    name = re.sub(r'[^a-zA-Z0-9_]', '_', name)
    name = re.sub(r'_+', '_', name).strip('_').lower()
    if not name:
        name = f"col_{uuid.uuid4().hex[:4]}"
    if name[0].isdigit():
        name = "c_" + name
    return name[:60]

async def ingest_dataframe(df: pd.DataFrame, dataset_name: str, engine) -> Tuple[str, Dict[str, Any]]:
    """Store dataframe into analytical DB and return table_name + profile"""
    # 56 + 1 + 6 = 63: stays within the datasets.py identifier regex (<=64 chars)
    # and the Postgres 63-byte identifier limit, so Postgres never silently
    # truncates the name and breaks allowlist matching downstream.
    table_name = f"{sanitize_table_name(dataset_name)[:56]}_{uuid.uuid4().hex[:6]}"
    profile = profile_dataframe(df)
    # infer sql types and create table
    # Use pandas to_sql via sync engine - need to handle async
    # For simplicity use sqlite compatible
    from sqlalchemy import text
    # Create table via pandas to_sql using sync connection
    # We'll use engine.sync_engine if available else create sync
    # Fallback: use sqlalchemy core
    import sqlalchemy
    from app.core.config import settings
    sync_url = settings.database_url_sync if "sqlite" not in settings.database_url else settings.database_url.replace("sqlite+aiosqlite","sqlite")
    sync_engine = sqlalchemy.create_engine(sync_url)
    df.to_sql(table_name, sync_engine, if_exists="replace", index=False)
    sync_engine.dispose()
    return table_name, profile

def validate_upload(filename: str, file_bytes: bytes, max_mb: int = 50) -> Tuple[bool, str]:
    if len(file_bytes) > max_mb * 1024 * 1024:
        return False, f"File exceeds {max_mb}MB limit"
    if len(file_bytes) == 0:
        return False, "Empty file"
    # Sanitize filename - prevent path traversal and dangerous names
    safe_name = sanitize_filename(filename)
    if not safe_name or safe_name in {".", ".."}:
        return False, "Invalid filename"
    # Extension allowlist (case-insensitive, no double extension trick)
    # Get true extension after sanitization
    if "." not in safe_name:
        return False, "Missing file extension"
    ext = safe_name.rsplit(".", 1)[-1].lower()
    allowed = {"csv","xlsx","xls","json"}
    if ext not in allowed:
        return False, f"Unsupported file type .{ext}. Allowed: {', '.join(allowed)}"
    # Magic bytes validation
    # XLSX is ZIP (PK), JSON starts with { or [, CSV printable
    # Reject executables
    if file_bytes[:2] == b"MZ":
        return False, "Executable files not allowed"
    if file_bytes[:4] == b"\x7fELF":
        return False, "Executable files not allowed"
    # XLSX must be ZIP
    if ext in ("xlsx","xls"):
        # Check for ZIP magic PK\x03\x04 or PK\x05\x06
        if not file_bytes.startswith(b"PK"):
            return False, "Invalid Excel file (missing ZIP signature)"
        # Simple ZIP bomb heuristic: decompressed size vs compressed
        # If file is 5KB but reports huge uncompressed, flag
        try:
            import zipfile, io
            z = zipfile.ZipFile(io.BytesIO(file_bytes))
            total_uncompressed = sum(i.file_size for i in z.infolist())
            if total_uncompressed > 100 * len(file_bytes) and total_uncompressed > 50*1024*1024:
                return False, "Potential ZIP bomb detected"
            # Check for path traversal in zip entries
            for info in z.infolist():
                if ".." in info.filename or info.filename.startswith("/"):
                    return False, "Invalid Excel file (path traversal in archive)"
        except Exception:
            # Not a valid zip - still reject if ext is xlsx
            if ext == "xlsx":
                return False, "Invalid Excel file (corrupt archive)"
    # JSON validation: must be parseable
    if ext == "json":
        try:
            # Quick check: first non-whitespace char
            stripped = file_bytes.lstrip()[:1]
            if stripped not in (b"{", b"["):
                return False, "Invalid JSON file"
        except:
            return False, "Invalid JSON file"
    # Formula injection detection (Excel/CSV)
    # We don't block but flag - however we should detect dangerous formula cells later during load
    return True, ""

def sanitize_filename(filename: str) -> str:
    """Prevent path traversal, null bytes, and dangerous names."""
    import os
    # Remove null bytes
    filename = filename.replace("\x00", "")
    # Take basename only
    filename = os.path.basename(filename)
    # Remove leading dots and spaces
    filename = filename.strip(" .")
    # Replace dangerous chars
    filename = re.sub(r'[<>:"/\\|?*]', '_', filename)
    # Limit length
    if len(filename) > 255:
        ext = filename.rsplit(".",1)[-1] if "." in filename else ""
        name = filename.rsplit(".",1)[0][:250]
        filename = f"{name}.{ext}" if ext else name
    return filename[:255]

def detect_malicious_cells(df: pd.DataFrame) -> list:
    """Detect formula injection (cells starting with =,+,-,@) which could execute in Excel."""
    malicious = []
    for col in df.columns:
        for idx, val in df[col].astype(str).items():
            if isinstance(val, str) and val.strip()[:1] in ("=", "+", "-", "@") and len(val.strip()) > 1:
                # Check if looks like formula (e.g., =CMD, =SUM, @SUM)
                if re.match(r'^[=+\-@]\s*(cmd|calc|system|HYPERLINK|SUM|AVERAGE|IMPORT)', val.strip(), re.IGNORECASE):
                    malicious.append({"row": idx, "column": col, "value": val[:50]})
                elif val.strip().startswith(("=", "+", "-", "@")) and any(c in val for c in ["(", ")"]):
                    # Generic formula-like with parentheses
                    malicious.append({"row": idx, "column": col, "value": val[:50]})
    return malicious

def sanitize_dataframe_for_storage(df: pd.DataFrame) -> pd.DataFrame:
    """Sanitize dataframe values to prevent formula injection and handle edge cases."""
    # Escape formula-like cells by prefixing with apostrophe, preserving nulls
    for col in df.columns:
        if df[col].dtype == object:
            def _sanitize(val):
                if pd.isna(val):
                    return val
                s = str(val)
                if s.strip()[:1] in ("=", "+", "-", "@"):
                    # Only escape if looks like formula (has alph chars or parens)
                    # But to be safe, escape all formula prefixes
                    return "'" + s
                return val
            df[col] = df[col].apply(_sanitize)
    # Handle duplicate columns (already sanitized but check)
    if len(df.columns) != len(set(df.columns)):
        # Make unique by appending suffix
        seen = {}
        new_cols = []
        for c in df.columns:
            if c in seen:
                seen[c] += 1
                new_cols.append(f"{c}_{seen[c]}")
            else:
                seen[c] = 0
                new_cols.append(c)
        df.columns = new_cols
    # Very long column names already truncated in sanitize_column
    # Handle extremely wide datasets (too many columns)
    if len(df.columns) > 500:
        raise ValueError("Too many columns (max 500)")
    return df
