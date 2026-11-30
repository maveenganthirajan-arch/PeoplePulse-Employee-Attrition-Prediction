"""Generate a realistic synthetic employee dataset (sample_employees.csv)."""
import numpy as np
import pandas as pd

rng = np.random.default_rng(42)
N = 1200
roles = {
    "Sales": ["Sales Executive", "Sales Manager", "Account Executive"],
    "Engineering": ["Software Engineer", "QA Engineer", "Tech Lead"],
    "HR": ["HR Executive", "Recruiter", "HR Manager"],
    "Finance": ["Accountant", "Financial Analyst", "Finance Manager"],
    "Marketing": ["Marketing Executive", "Content Strategist", "Brand Manager"],
    "Operations": ["Operations Analyst", "Supply Chain Lead", "Operations Manager"],
    "Customer Support": ["Support Agent", "Support Lead", "Quality Analyst"],
}
dept_w = [0.20, 0.25, 0.06, 0.09, 0.11, 0.14, 0.15]
dept_risk = {"Sales": 0.5, "Engineering": 0.0, "HR": -0.3, "Finance": -0.4,
             "Marketing": 0.1, "Operations": 0.0, "Customer Support": 0.6}
dept_pay = {"Sales": 1.0, "Engineering": 1.35, "HR": 0.9, "Finance": 1.1,
            "Marketing": 1.0, "Operations": 0.95, "Customer Support": 0.75}

dept = rng.choice(list(roles), N, p=dept_w)
age = np.clip(rng.normal(34, 7, N), 21, 60).round().astype(int)
exp = np.clip(age - 22 - rng.integers(0, 4, N), 0, 38)
years = np.minimum(exp, np.clip(rng.exponential(4, N), 0, 25).round())
income = (20000 + exp * 3200) * np.array([dept_pay[d] for d in dept]) * rng.normal(1, 0.12, N)
income = np.clip(income, 14000, 220000).round(-2)
overtime = rng.random(N) < 0.28
sat = rng.choice([1, 2, 3, 4], N, p=[0.15, 0.22, 0.38, 0.25])
wlb = rng.choice([1, 2, 3, 4], N, p=[0.10, 0.25, 0.45, 0.20])
dist = rng.integers(1, 40, N)
promo = np.minimum(rng.poisson(0.8, N), 4)
training = np.clip(rng.normal(28, 12, N), 0, 80).round()
perf = rng.choice([2, 3, 4, 5], N, p=[0.05, 0.50, 0.35, 0.10])
attendance = np.clip(92 + 2.2 * (sat - 2.5) - 2.5 * overtime + rng.normal(0, 4.5, N), 55, 100).round(1)

zinc = (income - income.mean()) / income.std()
zexp = (exp - exp.mean()) / exp.std()
z = (-3.75 + 1.1 * overtime + 0.9 * (sat <= 2) + 0.6 * (wlb <= 2) - 0.8 * zinc - 0.4 * zexp
     - 0.07 * (attendance - 92) + 0.025 * dist + 0.5 * ((promo == 0) & (years > 3))
     + np.array([dept_risk[d] for d in dept]))
left = rng.random(N) < 1 / (1 + np.exp(-z))

df = pd.DataFrame({
    "EmployeeID": [f"EMP{1000 + i}" for i in range(N)],
    "Age": age,
    "Gender": rng.choice(["Male", "Female"], N, p=[0.56, 0.44]),
    "Department": dept,
    "JobRole": [rng.choice(roles[d]) for d in dept],
    "MonthlyIncome": income.astype(int),
    "TotalExperience": exp,
    "YearsAtCompany": years.astype(int),
    "AttendancePercent": attendance,
    "OverTime": np.where(overtime, "Yes", "No"),
    "JobSatisfaction": sat,
    "WorkLifeBalance": wlb,
    "DistanceFromHome": dist,
    "PromotionsLast5Years": promo,
    "TrainingHours": training.astype(int),
    "PerformanceRating": perf,
    "Attrition": np.where(left, "Yes", "No"),
})
df.to_csv("sample_employees.csv", index=False)
print(df.shape, "attrition rate:", round(left.mean(), 3))
