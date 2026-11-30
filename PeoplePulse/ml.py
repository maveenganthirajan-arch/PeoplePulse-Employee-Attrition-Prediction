"""Machine-learning helpers for PeoplePulse."""
import numpy as np
import pandas as pd
from sklearn.compose import ColumnTransformer
from sklearn.ensemble import GradientBoostingClassifier, RandomForestClassifier
from sklearn.impute import SimpleImputer
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import (accuracy_score, confusion_matrix, f1_score,
                             precision_score, recall_score, roc_auc_score)
from sklearn.model_selection import train_test_split
from sklearn.pipeline import Pipeline
from sklearn.preprocessing import OneHotEncoder, StandardScaler

POSITIVE = {"yes", "y", "true", "1", "1.0", "left", "resigned", "attrited", "exit"}


def clean_target(s: pd.Series) -> pd.Series:
    """Convert any Yes/No-like column to 1 (left) / 0 (stayed)."""
    if pd.api.types.is_bool_dtype(s) or pd.api.types.is_numeric_dtype(s):
        return (s.fillna(0).astype(float) > 0).astype(int)
    return s.astype(str).str.strip().str.lower().isin(POSITIVE).astype(int)


def detect_target(df: pd.DataFrame):
    for kw in ["attrition", "resign", "churn", "turnover", "left", "exit"]:
        for c in df.columns:
            if kw in str(c).lower():
                return c
    for c in reversed(df.columns):
        if df[c].nunique() == 2:
            return c
    return None


def id_columns(df: pd.DataFrame, target) -> list:
    out = []
    for c in df.columns:
        if c == target:
            continue
        name = str(c).lower().replace(" ", "")
        if name.endswith("id") or name in {"employeenumber", "empno", "empcode", "name"}:
            out.append(c)
        elif df[c].nunique() <= 1:
            out.append(c)
        elif df[c].dtype == object and df[c].nunique() > 0.9 * len(df):
            out.append(c)
    return out


def feature_frame(df: pd.DataFrame, target) -> pd.DataFrame:
    return df.drop(columns=[target] + id_columns(df, target))


def make_preprocessor(X: pd.DataFrame) -> ColumnTransformer:
    num = X.select_dtypes(include="number").columns.tolist()
    cat = [c for c in X.columns if c not in num]
    return ColumnTransformer([
        ("num", Pipeline([("imp", SimpleImputer(strategy="median")), ("sc", StandardScaler())]), num),
        ("cat", Pipeline([("imp", SimpleImputer(strategy="most_frequent")),
                          ("oh", OneHotEncoder(handle_unknown="ignore", sparse_output=False))]), cat),
    ])


def train_all(X: pd.DataFrame, y: pd.Series, test_size: float = 0.25) -> dict:
    """Train Random Forest, Gradient Boosting and Logistic Regression."""
    X_tr, X_te, y_tr, y_te = train_test_split(X, y, test_size=test_size, stratify=y, random_state=42)
    models = {
        "Random Forest": RandomForestClassifier(n_estimators=300, min_samples_leaf=3,
                                                class_weight="balanced", random_state=42, n_jobs=-1),
        "Gradient Boosting": GradientBoostingClassifier(random_state=42),
        "Logistic Regression": LogisticRegression(max_iter=2000, class_weight="balanced"),
    }
    results = {}
    for name, clf in models.items():
        pipe = Pipeline([("prep", make_preprocessor(X)), ("clf", clf)]).fit(X_tr, y_tr)
        pred, proba = pipe.predict(X_te), pipe.predict_proba(X_te)[:, 1]
        results[name] = {
            "pipe": pipe,
            "metrics": {
                "Accuracy": accuracy_score(y_te, pred),
                "Precision": precision_score(y_te, pred, zero_division=0),
                "Recall": recall_score(y_te, pred, zero_division=0),
                "F1-score": f1_score(y_te, pred, zero_division=0),
                "ROC-AUC": roc_auc_score(y_te, proba),
            },
            "cm": confusion_matrix(y_te, pred, labels=[0, 1]),
        }
    return results


def feature_importance(pipe: Pipeline, X: pd.DataFrame) -> pd.Series:
    """Importance aggregated back to the original columns."""
    names = pipe.named_steps["prep"].get_feature_names_out()
    clf = pipe.named_steps["clf"]
    imp = clf.feature_importances_ if hasattr(clf, "feature_importances_") else np.abs(clf.coef_[0])
    agg = {}
    for n, v in zip(names, imp):
        base = n.split("__", 1)[1]
        owners = [c for c in X.columns if base == str(c) or base.startswith(f"{c}_")]
        key = max(owners, key=lambda c: len(str(c))) if owners else base
        agg[key] = agg.get(key, 0) + v
    s = pd.Series(agg)
    return (s / s.sum()).sort_values(ascending=False)


def risk_band(p) -> pd.Series:
    return pd.cut(p, [-0.01, 0.30, 0.60, 1.01], labels=["Low", "Medium", "High"])
