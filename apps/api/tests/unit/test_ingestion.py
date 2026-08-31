import io, json
import pandas as pd
from app.services.ingestion import load_dataframe, sanitize_column, validate_upload

def test_sanitize_column():
    assert sanitize_column("My Column!") == "my_column"
    assert sanitize_column("123") == "c_123"
    assert sanitize_column("") .startswith("col_")

def test_load_csv():
    csv = b"a,b\n1,2\n3,4\n"
    df = load_dataframe(csv, "test.csv")
    assert len(df)==2
    assert list(df.columns)==["a","b"]

def test_load_csv_semicolon():
    csv = "a;b\n1;2\n".encode()
    df = load_dataframe(csv, "test.csv")
    assert len(df)==1

def test_load_json_list():
    data = json.dumps([{"a":1},{"a":2}]).encode()
    df = load_dataframe(data, "test.json")
    assert len(df)==2

def test_load_xlsx():
    df0 = pd.DataFrame({"a":[1,2]})
    buf = io.BytesIO()
    df0.to_excel(buf, index=False)
    df = load_dataframe(buf.getvalue(), "test.xlsx")
    assert len(df)==2

def test_validate_upload_ok():
    ok,_ = validate_upload("test.csv", b"a,b\n1,2")
    assert ok

def test_validate_upload_block_exe():
    ok,err = validate_upload("test.csv", b"MZfake")
    assert not ok

def test_validate_upload_too_large():
    ok,_ = validate_upload("test.csv", b"x"* (51*1024*1024), max_mb=50)
    assert not ok

def test_empty_file():
    try:
        load_dataframe(b"", "test.csv")
        assert False
    except ValueError:
        assert True
