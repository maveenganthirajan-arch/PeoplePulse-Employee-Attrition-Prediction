# 🫀 PeoplePulse: Employee Attrition Intelligence

Predict resignation risk, analyze salary, experience and attendance, compare ML models and build a Power BI dashboard.

## Run locally
```bash
pip install -r requirements.txt
python -m streamlit run app.py
```

## Features
- KPI cards, department-wise attrition charts
- Salary, experience and attendance analysis
- Random Forest, Gradient Boosting, Logistic Regression
- Accuracy, precision, recall, F1-score, ROC-AUC, confusion matrix
- Risk-score simulator and top at-risk employees, downloadable as CSV
- CSV upload with automatic attrition-column detection
- Power BI guide with DAX measures (`POWERBI_GUIDE.md`, `powerbi_theme.json`)

## Files
`app.py` UI | `ml.py` models | `generate_data.py` creates `sample_employees.csv` | `POWERBI_GUIDE.md` | `powerbi_theme.json`

## Deploy
Push to GitHub and deploy `app.py` at https://share.streamlit.io
