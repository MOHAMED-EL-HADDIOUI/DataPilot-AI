import pandas as pd
import numpy as np
from app.services.analytics_engine import detect_anomalies_zscore, detect_anomalies_iqr, forecast_simple, detect_trend, profile_dataframe, chart_recommendation

def test_zscore_anomaly():
    s = pd.Series([1,1,1,1,100])
    r = detect_anomalies_zscore(s, threshold=1.5)
    assert r["count"] >= 1

def test_iqr_anomaly():
    s = pd.Series([10,12,11,13,100])
    r = detect_anomalies_iqr(s)
    assert r["count"] >= 1

def test_forecast():
    s = pd.Series([10,20,30,40,50])
    r = forecast_simple(s, periods=3)
    assert len(r["forecast"]) == 3
    assert r["forecast"][0] > 50

def test_forecast_insufficient():
    s = pd.Series([1,2])
    r = forecast_simple(s)
    assert r["method"] == "insufficient_data"

def test_trend_increasing():
    s = pd.Series([1,2,3,4,5,6])
    r = detect_trend(s)
    assert r["trend"] == "increasing"

def test_trend_decreasing():
    s = pd.Series([6,5,4,3,2,1])
    r = detect_trend(s)
    assert r["trend"] == "decreasing"

def test_profile():
    df = pd.DataFrame({"email": ["a@b.com","c@d.com"], "amount": [100,200], "region": ["FR","MA"]})
    p = profile_dataframe(df)
    assert p["row_count"]==2
    assert p["columns"]["email"]["is_pii"] is True
    assert p["quality_score"] > 90

def test_chart_recommendation():
    df = pd.DataFrame({"month": ["2024-01","2024-02"], "revenue": [100,200]})
    rec = chart_recommendation(df, "month", "revenue")
    assert rec["type"] in ("line","bar")

def test_profile_empty():
    df = pd.DataFrame({"a": []})
    p = profile_dataframe(df)
    assert p["row_count"]==0
