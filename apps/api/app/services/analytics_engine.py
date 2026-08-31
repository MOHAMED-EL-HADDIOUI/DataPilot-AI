import pandas as pd
import numpy as np
from typing import Dict, Any, List, Tuple
from sklearn.ensemble import IsolationForest
from scipy import stats

def detect_anomalies_zscore(series: pd.Series, threshold: float = 3.0) -> Dict[str, Any]:
    s = series.dropna()
    if s.empty or s.nunique() <= 1:
        return {"method": "zscore", "threshold": threshold, "count": 0, "indices": [], "values": [], "note": "constant or empty series"}
    # Handle constant series where std=0 -> zscore yields NaN
    try:
        z = np.abs(stats.zscore(s))
        # stats.zscore returns NaN for constant; filter
        if np.all(np.isnan(z)):
            return {"method": "zscore", "threshold": threshold, "count": 0, "indices": [], "values": []}
        anomalies = s[z > threshold]
        return {"method": "zscore", "threshold": threshold, "count": int(len(anomalies)), "indices": anomalies.index.tolist(), "values": anomalies.tolist()}
    except Exception as e:
        return {"method": "zscore", "threshold": threshold, "count": 0, "indices": [], "values": [], "error": str(e)}

def detect_anomalies_iqr(series: pd.Series) -> Dict[str, Any]:
    s = series.dropna()
    if s.empty:
        return {"method": "iqr", "count": 0, "values": [], "note": "empty series"}
    try:
        q1 = s.quantile(0.25)
        q3 = s.quantile(0.75)
        # Handle non-numeric or constant
        if pd.isna(q1) or pd.isna(q3):
            return {"method": "iqr", "count": 0, "values": []}
        iqr = q3 - q1
        lower = q1 - 1.5*iqr
        upper = q3 + 1.5*iqr
        anomalies = s[(s < lower) | (s > upper)]
        return {"method": "iqr", "q1": float(q1), "q3": float(q3), "lower": float(lower), "upper": float(upper), "count": int(len(anomalies)), "values": anomalies.tolist()}
    except Exception as e:
        return {"method": "iqr", "count": 0, "values": [], "error": str(e)}

def detect_anomalies_isolation(series: pd.Series) -> Dict[str, Any]:
    if len(series) < 10:
        return {"method": "isolation_forest", "count": 0, "values": []}
    X = series.dropna().values.reshape(-1,1)
    clf = IsolationForest(contamination=0.05, random_state=42)
    preds = clf.fit_predict(X)
    anomalies = series[preds == -1]
    return {"method": "isolation_forest", "count": int(len(anomalies)), "values": anomalies.tolist()}

def forecast_simple(series: pd.Series, periods: int = 3) -> Dict[str, Any]:
    """Simple linear trend + seasonal naive forecast. Clearly labeled as simple."""
    s = series.dropna().replace([np.inf, -np.inf], np.nan).dropna()
    if len(s) < 4:
        return {"forecast": [], "method": "insufficient_data", "note": "Need at least 4 historical points", "periods": periods, "historical_count": len(s)}
    # Check for constant series
    if s.nunique() <= 1:
        val = float(s.iloc[0])
        return {"method": "constant", "forecast": [val]*periods, "lower": [val]*periods, "upper": [val]*periods, "periods": periods, "note": "Constant series - forecast equals last value"}
    x = np.arange(len(s))
    y = s.values.astype(float)
    # Handle large values, non-finite
    if not np.all(np.isfinite(y)):
        return {"forecast": [], "method": "invalid_data", "note": "Non-finite values in series"}
    try:
        slope, intercept, r, p, se = stats.linregress(x, y)
        if np.isnan(slope) or np.isnan(intercept):
            return {"forecast": [], "method": "invalid_regression", "note": "Regression produced NaN"}
        future_x = np.arange(len(s), len(s)+periods)
        forecast = slope * future_x + intercept
        residuals = y - (slope*x + intercept)
        std = np.std(residuals)
        if np.isnan(std) or std == 0:
            std = 0
        lower = forecast - 1.96*std
        upper = forecast + 1.96*std
        # Label clearly
        return {
            "method": "linear_trend_simple",
            "historical": [float(v) for v in y],
            "slope": float(slope),
            "r_squared": float(r**2) if not np.isnan(r) else 0.0,
            "p_value": float(p) if not np.isnan(p) else 1.0,
            "forecast": [float(v) for v in forecast],
            "lower": [float(v) for v in lower],
            "upper": [float(v) for v in upper],
            "periods": periods,
            "disclaimer": "Simple linear trend; not advanced predictive AI. Prediction interval is 95% based on residual std.",
            "note": "Historical vs Forecast clearly separated; do not present projected as observed."
        }
    except Exception as e:
        return {"forecast": [], "method": "error", "error": str(e)}

def contribution_analysis(df: pd.DataFrame, group_col: str, value_col: str, period_col: str = None) -> List[Dict[str, Any]]:
    """Analyze contribution by group to overall change"""
    if period_col and period_col in df.columns:
        periods = sorted(df[period_col].unique())
        if len(periods) >= 2:
            p0, p1 = periods[-2], periods[-1]
            g0 = df[df[period_col]==p0].groupby(group_col)[value_col].sum()
            g1 = df[df[period_col]==p1].groupby(group_col)[value_col].sum()
            total0 = g0.sum()
            total1 = g1.sum()
            total_change = total1 - total0
            results = []
            for g in g1.index:
                v0 = g0.get(g, 0)
                v1 = g1.get(g, 0)
                delta = v1 - v0
                contrib = (delta / total0 * 100) if total0 != 0 else 0
                pct_change = ((v1 - v0)/v0*100) if v0 != 0 else 0
                results.append({"group": str(g), "prev": float(v0), "curr": float(v1), "delta": float(delta), "pct_change": float(pct_change), "contribution_pct": float(contrib)})
            results.sort(key=lambda x: x["delta"])
            return results
    # fallback: share analysis
    grouped = df.groupby(group_col)[value_col].sum().sort_values(ascending=False)
    total = grouped.sum()
    return [{"group": str(k), "value": float(v), "share_pct": float(v/total*100)} for k,v in grouped.items()]

def detect_trend(series: pd.Series) -> Dict[str, Any]:
    s = series.dropna().replace([np.inf, -np.inf], np.nan).dropna()
    if len(s) < 3:
        return {"trend": "insufficient_data", "note": "Need at least 3 points"}
    if s.nunique() <= 1:
        return {"trend": "stable", "slope": 0.0, "p_value": 1.0, "r_squared": 0.0, "note": "Constant series"}
    x = np.arange(len(s))
    y = s.values.astype(float)
    try:
        slope, intercept, r, p, se = stats.linregress(x, y)
        if np.isnan(p) or np.isnan(slope):
            return {"trend": "stable", "slope": 0.0, "p_value": 1.0, "r_squared": 0.0}
        if p > 0.05:
            trend = "stable"
        elif slope > 0:
            trend = "increasing"
        else:
            trend = "decreasing"
        return {"trend": trend, "slope": float(slope), "p_value": float(p), "r_squared": float(r**2) if not np.isnan(r) else 0.0}
    except Exception as e:
        return {"trend": "error", "error": str(e)}

def chart_recommendation(df: pd.DataFrame, x_col: str = None, y_col: str = None) -> Dict[str, Any]:
    """Auto-determine best chart type"""
    if df.empty:
        return {"type": "empty"}
    # Heuristics
    if x_col and y_col:
        if pd.api.types.is_datetime64_any_dtype(df[x_col]) or "date" in x_col.lower() or "month" in x_col.lower():
            return {"type": "line", "x": x_col, "y": y_col}
        if df[x_col].nunique() > 20:
            return {"type": "line", "x": x_col, "y": y_col}
        return {"type": "bar", "x": x_col, "y": y_col}
    # fallback based on shape
    num_cols = df.select_dtypes(include=[np.number]).columns.tolist()
    cat_cols = df.select_dtypes(include=['object', 'category']).columns.tolist()
    if len(num_cols) >= 2 and len(cat_cols) == 0:
        return {"type": "scatter", "x": num_cols[0], "y": num_cols[1]}
    if len(cat_cols) >= 1 and len(num_cols) >= 1:
        return {"type": "bar", "x": cat_cols[0], "y": num_cols[0]}
    return {"type": "table"}

def _safe_float(v):
    try:
        f = float(v)
        if np.isnan(f) or np.isinf(f):
            return None
        return f
    except:
        return None

def profile_dataframe(df: pd.DataFrame) -> Dict[str, Any]:
    profile = {}
    for col in df.columns:
        s = df[col]
        dtype = str(s.dtype)
        null_pct = float(s.isna().mean() * 100)
        unique = int(s.nunique(dropna=True))
        stats_dict = {"dtype": dtype, "null_pct": round(null_pct,2), "unique": unique}
        if pd.api.types.is_numeric_dtype(s):
            stats_dict.update({
                "min": _safe_float(s.min()) if not s.empty else None,
                "max": _safe_float(s.max()) if not s.empty else None,
                "mean": _safe_float(s.mean()) if not s.empty else None,
                "median": _safe_float(s.median()) if not s.empty else None,
                "std": _safe_float(s.std()) if not s.empty else None
            })
        else:
            stats_dict["sample_values"] = s.dropna().astype(str).head(5).tolist()
        # PII heuristic - expanded per spec
        col_lower = col.lower()
        pii_keywords = ["email","phone","address","ssn","national_id","passport","payment","card","cvv","iban","personal","identifier","birth","dob","national","citizen","name"]
        stats_dict["is_pii"] = any(k in col_lower for k in pii_keywords)
        # Refine: product_name not pii if other columns suggest product
        if col_lower in ("product_name","item_name") and "product" in col_lower:
            # If table is clearly product table, lower pii risk, but keep as pii for safety
            stats_dict["is_pii_reason"] = "product name - low risk"
        if stats_dict["is_pii"]:
            stats_dict["is_pii_reason"] = f"keyword match: {col_lower}"
        profile[col] = stats_dict
    # quality score: 100 - avg null pct - duplicate penalty
    avg_null = np.mean([v["null_pct"] for v in profile.values()]) if profile else 0
    dup_pct = float(df.duplicated().mean()*100) if len(df)>0 else 0
    quality = max(0, 100 - avg_null*0.5 - dup_pct*0.5 - (5 if df.empty else 0))
    # Ensure JSON serializable (convert np types)
    quality = float(quality) if not np.isnan(quality) else 0.0
    dup_pct = float(dup_pct) if not np.isnan(dup_pct) else 0.0
    return {"columns": profile, "row_count": int(len(df)), "column_count": int(len(df.columns)), "duplicate_pct": round(dup_pct,2), "quality_score": round(quality,1), "sample_rows": df.head(5).to_dict(orient="records")}
