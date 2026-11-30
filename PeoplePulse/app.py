"""PeoplePulse - Employee Attrition Intelligence (Streamlit)."""
from pathlib import Path

import altair as alt
import numpy as np
import pandas as pd
import streamlit as st

from ml import (clean_target, detect_target, feature_frame, feature_importance,
                risk_band, train_all)

HERE = Path(__file__).parent
SAMPLE = HERE / "sample_employees.csv"
TEAL, CORAL, NAVY = "#2dd4bf", "#fb7185", "#0e1f36"

st.set_page_config(page_title="PeoplePulse", page_icon="🫀", layout="wide")
st.markdown("""
<style>
.stApp {background: radial-gradient(circle at 10% 0%, #0f3b4a 0%, #07111f 45%, #050b16 100%);}
.hero {padding: 26px 30px; border-radius: 20px; margin-bottom: 16px;
  background: linear-gradient(120deg, rgba(20,184,166,.28), rgba(14,31,54,.9));
  border: 1px solid rgba(45,212,191,.35); box-shadow: 0 10px 40px rgba(20,184,166,.15);}
.hero h1 {margin:0; font-size: 2.4rem; background: linear-gradient(90deg,#5eead4,#38bdf8);
  -webkit-background-clip:text; -webkit-text-fill-color:transparent;}
.hero p {margin:6px 0 0; color:#a7c7cf;}
.kpi {padding:16px 18px; border-radius:16px; background: rgba(14,31,54,.85);
  border:1px solid rgba(45,212,191,.28); text-align:center;}
.kpi .v {font-size:1.9rem; font-weight:700;}
.kpi .l {color:#8fb3bd; font-size:.78rem; letter-spacing:.08em; text-transform:uppercase;}
.meter {height:14px; border-radius:8px; background:#12304a; overflow:hidden; margin-top:8px;}
.meter div {height:100%;}
section[data-testid="stSidebar"] {background:#081726; border-right:1px solid rgba(45,212,191,.25);}
div.stDownloadButton > button {border-radius:12px; border:0; color:#04121c; font-weight:700;
  background: linear-gradient(90deg,#2dd4bf,#38bdf8);}
</style>
<div class="hero"><h1>🫀 PeoplePulse</h1>
<p>Employee Attrition Intelligence: analyze why people leave, predict who is at risk, and export for Power BI.</p></div>
""", unsafe_allow_html=True)


def kpi(col, label, value, color="#e2f4f1"):
    col.markdown(f'<div class="kpi"><div class="v" style="color:{color}">{value}</div>'
                 f'<div class="l">{label}</div></div>', unsafe_allow_html=True)


def find_col(df, keywords, numeric=False):
    for kw in keywords:
        for c in df.columns:
            if kw in str(c).lower().replace(" ", "") and (not numeric or pd.api.types.is_numeric_dtype(df[c])):
                return c
    return None


def rate_chart(frame, field, order=None, height=300):
    g = frame.groupby(field, observed=True)["_Left"].agg(rate="mean", n="size", left="sum").reset_index()
    g = g.sort_values("rate", ascending=False) if order is None else g
    sort = list(g[field]) if order is None else order
    return alt.Chart(g).mark_bar(cornerRadiusTopLeft=6, cornerRadiusTopRight=6).encode(
        x=alt.X(field, type="nominal", sort=sort, title=None, axis=alt.Axis(labelAngle=-30)),
        y=alt.Y("rate:Q", axis=alt.Axis(format="%"), title="Attrition rate"),
        color=alt.Color("rate:Q", scale=alt.Scale(range=["#115e59", TEAL, CORAL]), legend=None),
        tooltip=[field, alt.Tooltip("rate:Q", format=".1%"), alt.Tooltip("n:Q", title="Employees"),
                 alt.Tooltip("left:Q", title="Left")]).properties(height=height)


def binned(data, col, bins=5):
    try:
        b = pd.qcut(data[col], bins, duplicates="drop")
    except Exception:
        b = pd.cut(data[col], bins)
    labels = b.map(lambda iv: f"{iv.left:,.0f}-{iv.right:,.0f}" if pd.notna(iv) else "NA")
    out = data.assign(**{f"{col} range": labels})
    order = list(dict.fromkeys(labels[np.argsort(b.cat.codes.values, kind="stable")]))
    return out, f"{col} range", order


def box_chart(data, col):
    return alt.Chart(data).mark_boxplot(size=40, extent="min-max").encode(
        x=alt.X("Status:N", title=None), y=alt.Y(col, type="quantitative", scale=alt.Scale(zero=False)),
        color=alt.Color("Status:N", scale=alt.Scale(domain=["Stayed", "Left"], range=[TEAL, CORAL]),
                        legend=None)).properties(height=300)


@st.cache_data(show_spinner="Training Random Forest, Gradient Boosting and Logistic Regression...")
def run_training(X, y):
    return train_all(X, y)


# ---------------- Sidebar ----------------
with st.sidebar:
    st.header("📂 Data")
    up = st.file_uploader("Upload employee CSV", type=["csv"])
    use_sample = st.checkbox("Use sample dataset", value=up is None)
    st.caption("Needs a Yes/No attrition column. ID columns are ignored automatically.")

df = None
if up is not None:
    for enc in ("utf-8", "latin-1"):
        try:
            up.seek(0)
            df = pd.read_csv(up, encoding=enc)
            break
        except Exception:
            df = None
elif use_sample:
    df = pd.read_csv(SAMPLE)
if df is None or df.empty:
    st.info("👈 Upload a CSV or tick **Use sample dataset** to begin.")
    st.stop()
df = df.dropna(how="all").reset_index(drop=True)

guess = detect_target(df)
cols = list(df.columns)
with st.sidebar:
    target = st.selectbox("Attrition column (auto-detected)", cols,
                          index=cols.index(guess) if guess in cols else len(cols) - 1)

y = clean_target(df[target])
if y.nunique() < 2 or y.sum() < 10 or (len(y) - y.sum()) < 10:
    st.error("The attrition column needs at least 10 employees in each class (left / stayed).")
    st.stop()

X = feature_frame(df, target)
data = df.copy()
data["_Left"] = y.values
data["Status"] = np.where(y == 1, "Left", "Stayed")

dept = find_col(df, ["department", "dept"])
income = find_col(df, ["income", "salary", "wage", "pay"], numeric=True)
exp = find_col(df, ["totalexperience", "experience", "yearsofexp", "tenure", "yearsatcompany"], numeric=True)
att = find_col(df, ["attendance"], numeric=True)

results = run_training(X, y)
best = max(results, key=lambda m: results[m]["metrics"]["F1-score"])
with st.sidebar:
    model_name = st.selectbox("Model for risk scoring", list(results), index=list(results).index(best))

tabs = st.tabs(["📊 Overview", "💰 Salary · Experience · Attendance", "🤖 Model Performance",
                "🎯 Risk Score", "📈 Power BI Guide"])

# ---------------- Overview ----------------
with tabs[0]:
    c = st.columns(5)
    kpi(c[0], "Employees", f"{len(data):,}")
    kpi(c[1], "Employees left", f"{int(y.sum()):,}", CORAL)
    kpi(c[2], "Attrition rate", f"{y.mean():.1%}", CORAL)
    kpi(c[3], "Avg monthly income", f"{data[income].mean():,.0f}" if income else "n/a", TEAL)
    kpi(c[4], "Avg attendance", f"{data[att].mean():.1f}%" if att else "n/a", TEAL)
    st.write("")
    cats = [c for c in X.columns if not pd.api.types.is_numeric_dtype(X[c]) and X[c].nunique() <= 15]
    left_c, right_c = st.columns(2)
    first = dept if dept else (cats[0] if cats else None)
    if first:
        with left_c:
            st.subheader(f"Attrition rate by {first}")
            st.altair_chart(rate_chart(data, first), width="stretch")
        with right_c:
            pick = st.selectbox("Break down by", cats, index=cats.index(first) if first in cats else 0)
            st.subheader(f"Headcount by {pick}")
            g = data.groupby([pick, "Status"]).size().reset_index(name="count")
            st.altair_chart(alt.Chart(g).mark_bar().encode(
                x=alt.X("count:Q", title="Employees"), y=alt.Y(pick, type="nominal", sort="-x", title=None),
                color=alt.Color("Status:N", scale=alt.Scale(domain=["Stayed", "Left"], range=[TEAL, CORAL])),
                tooltip=[pick, "Status", "count"]).properties(height=300), width="stretch")
    else:
        st.info("No categorical columns found for department-style charts.")

# ---------------- Salary / experience / attendance ----------------
with tabs[1]:
    shown = False
    for col, title in [(income, "Salary"), (exp, "Experience"), (att, "Attendance")]:
        if col is None:
            continue
        shown = True
        st.subheader(f"{title} ({col})")
        a, b = st.columns(2)
        frame, field, order = binned(data, col)
        a.caption("Attrition rate by band")
        a.altair_chart(rate_chart(frame, field, order), width="stretch")
        b.caption("Distribution: stayed vs left")
        b.altair_chart(box_chart(data, col), width="stretch")
        s, l = data.loc[y == 0, col].mean(), data.loc[y == 1, col].mean()
        st.caption(f"Average for those who stayed: **{s:,.1f}** | those who left: **{l:,.1f}** "
                   f"(gap {((s - l) / s if s else 0):+.1%})")
    if not shown:
        st.info("No salary, experience or attendance columns were detected in this file.")

# ---------------- Model performance ----------------
with tabs[2]:
    st.caption("Models are trained on 75% of employees and evaluated on the unseen 25%.")
    mt = pd.DataFrame({m: r["metrics"] for m, r in results.items()}).T
    st.dataframe(mt.style.format("{:.3f}").highlight_max(axis=0, color="#115e59"), width="stretch")
    long = mt.reset_index().melt("index", var_name="Metric", value_name="Score").rename(columns={"index": "Model"})
    st.altair_chart(alt.Chart(long).mark_bar(cornerRadiusTopLeft=4, cornerRadiusTopRight=4).encode(
        x=alt.X("Metric:N", title=None), xOffset="Model:N", y=alt.Y("Score:Q", scale=alt.Scale(domain=[0, 1])),
        color=alt.Color("Model:N", scale=alt.Scale(range=[TEAL, "#38bdf8", CORAL])),
        tooltip=["Model", "Metric", alt.Tooltip("Score:Q", format=".3f")]).properties(height=320),
        width="stretch")

    m = st.radio("Inspect model", list(results), index=list(results).index(best), horizontal=True)
    l, r = st.columns(2)
    cm = results[m]["cm"]
    cmdf = pd.DataFrame([(["Stayed", "Left"][i], ["Stayed", "Left"][j], int(cm[i, j]))
                         for i in range(2) for j in range(2)], columns=["Actual", "Predicted", "n"])
    base = alt.Chart(cmdf).encode(x=alt.X("Predicted:N", title="Predicted"),
                                  y=alt.Y("Actual:N", title="Actual", sort=["Stayed", "Left"]))
    heat = base.mark_rect(cornerRadius=6).encode(
        color=alt.Color("n:Q", scale=alt.Scale(range=["#0e2a3d", TEAL]), legend=None))
    txt = base.mark_text(fontSize=26, fontWeight="bold", color="white").encode(text="n:Q")
    l.subheader(f"Confusion matrix: {m}")
    l.altair_chart((heat + txt).properties(height=300), width="stretch")
    imp = feature_importance(results[m]["pipe"], X).head(10).reset_index()
    imp.columns = ["Feature", "Importance"]
    r.subheader("Top drivers of attrition")
    r.altair_chart(alt.Chart(imp).mark_bar(color=TEAL, cornerRadiusEnd=6).encode(
        y=alt.Y("Feature:N", sort="-x", title=None), x=alt.X("Importance:Q", axis=alt.Axis(format="%")),
        tooltip=["Feature", alt.Tooltip("Importance:Q", format=".1%")]).properties(height=300),
        width="stretch")

# ---------------- Risk score ----------------
with tabs[3]:
    pipe = results[model_name]["pipe"]
    proba = pipe.predict_proba(X)[:, 1]
    scored = df.copy()
    scored["RiskScore"] = np.round(proba, 3)
    scored["RiskBand"] = risk_band(proba).astype(str)

    st.subheader("🎛️ Risk-score simulator")
    st.caption("Change the values to see how one employee's resignation risk moves.")
    row = {}
    grid = st.columns(4)
    for i, col in enumerate(X.columns):
        with grid[i % 4]:
            if pd.api.types.is_numeric_dtype(X[col]):
                row[col] = st.number_input(col, value=float(X[col].median()), key=f"sim_{col}")
            else:
                opts = sorted(X[col].dropna().astype(str).unique())
                mode = str(X[col].mode().iloc[0])
                row[col] = st.selectbox(col, opts, index=opts.index(mode), key=f"sim_{col}")
    p = float(pipe.predict_proba(pd.DataFrame([row], columns=X.columns))[0, 1])
    band = str(risk_band(pd.Series([p])).iloc[0])
    colr = {"Low": TEAL, "Medium": "#fbbf24", "High": CORAL}[band]
    st.markdown(f'<div class="kpi"><div class="l">Resignation risk</div>'
                f'<div class="v" style="color:{colr}">{p:.0%} · {band}</div>'
                f'<div class="meter"><div style="width:{p * 100:.0f}%;background:{colr}"></div></div></div>',
                unsafe_allow_html=True)

    st.subheader("Employees by risk band")
    bands = scored["RiskBand"].value_counts().reindex(["Low", "Medium", "High"], fill_value=0)
    c = st.columns(3)
    for cc, b, k in zip(c, bands.index, [TEAL, "#fbbf24", CORAL]):
        kpi(cc, f"{b} risk", f"{bands[b]:,}", k)
    st.write("")
    st.subheader("Top 15 at-risk employees")
    st.dataframe(scored.sort_values("RiskScore", ascending=False).head(15), width="stretch",
                 column_config={"RiskScore": st.column_config.ProgressColumn(
                     "RiskScore", min_value=0.0, max_value=1.0, format="%.2f")})
    st.caption("Scores for existing employees are computed on the same data the model learned from, "
               "so use them for ranking, not as an accuracy measure.")
    st.download_button("⬇️ Download scored employees (CSV for Power BI)",
                       scored.to_csv(index=False).encode("utf-8"), "peoplepulse_scored.csv", "text/csv")

# ---------------- Power BI guide ----------------
with tabs[4]:
    guide = (HERE / "POWERBI_GUIDE.md").read_text(encoding="utf-8")
    st.download_button("⬇️ Download Power BI guide (.md)", guide.encode("utf-8"), "POWERBI_GUIDE.md")
    st.markdown(guide)
