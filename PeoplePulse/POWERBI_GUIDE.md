# Power BI Dashboard Guide: PeoplePulse

Build a dark navy and teal attrition dashboard in about 30 minutes.

## 1. Get the data
1. In the Streamlit app open **Risk Score** and download `peoplepulse_scored.csv` (it already contains `RiskScore` and `RiskBand`). You can also use `sample_employees.csv`.
2. Power BI Desktop: **Home > Get data > Text/CSV**, select the file, click **Transform Data**.
3. In Power Query check types: `MonthlyIncome`, `AttendancePercent` as Decimal, `Age`, `TotalExperience` as Whole Number, text columns as Text. Rename the table to `Employees`, then **Close & Apply**.

## 2. Apply the theme
**View > Themes > Browse for themes**, choose `powerbi_theme.json`. Set the page background to `#07111f` in **Format page > Canvas background**.

## 3. Calculated columns
Add these under **Table tools > New column** (or via Modeling).

```DAX
Attrition Flag = IF(Employees[Attrition] = "Yes", 1, 0)

Income Band =
SWITCH(
    TRUE(),
    Employees[MonthlyIncome] < 30000, "1. Under 30K",
    Employees[MonthlyIncome] < 60000, "2. 30K-60K",
    Employees[MonthlyIncome] < 100000, "3. 60K-100K",
    "4. 100K+"
)

Experience Band =
SWITCH(
    TRUE(),
    Employees[TotalExperience] < 3, "1. 0-2 yrs",
    Employees[TotalExperience] < 8, "2. 3-7 yrs",
    Employees[TotalExperience] < 15, "3. 8-14 yrs",
    "4. 15+ yrs"
)

Attendance Band =
SWITCH(
    TRUE(),
    Employees[AttendancePercent] < 85, "1. Below 85%",
    Employees[AttendancePercent] < 92, "2. 85-92%",
    Employees[AttendancePercent] < 97, "3. 92-97%",
    "4. 97%+"
)
```
The number prefixes keep bands in order. Alternatively select the column and use **Sort by column**.

## 4. DAX measures
Create a table named `_Measures` (**Enter data**, one empty column) and add these with **New measure**.

```DAX
Total Employees = COUNTROWS(Employees)

Attrition Count =
CALCULATE(COUNTROWS(Employees), Employees[Attrition] = "Yes")

Attrition Rate = DIVIDE([Attrition Count], [Total Employees], 0)

Retention Rate = 1 - [Attrition Rate]

Company Attrition Rate =
CALCULATE([Attrition Rate], ALL(Employees))

Variance vs Company = [Attrition Rate] - [Company Attrition Rate]

Avg Monthly Income = AVERAGE(Employees[MonthlyIncome])

Avg Income (Leavers) =
CALCULATE([Avg Monthly Income], Employees[Attrition] = "Yes")

Avg Income (Stayers) =
CALCULATE([Avg Monthly Income], Employees[Attrition] = "No")

Income Gap % =
DIVIDE([Avg Income (Stayers)] - [Avg Income (Leavers)], [Avg Income (Stayers)], 0)

Avg Attendance = AVERAGE(Employees[AttendancePercent])

Avg Experience = AVERAGE(Employees[TotalExperience])

Overtime Attrition Rate =
CALCULATE([Attrition Rate], Employees[OverTime] = "Yes")

No Overtime Attrition Rate =
CALCULATE([Attrition Rate], Employees[OverTime] = "No")

High Risk Employees =
CALCULATE(COUNTROWS(Employees), Employees[RiskBand] = "High")

Avg Risk Score = AVERAGE(Employees[RiskScore])

Estimated Replacement Cost =
[Attrition Count] * [Avg Income (Leavers)] * 6
```
`Estimated Replacement Cost` assumes about 6 months of salary per replacement. Change the multiplier to match your company.

## 5. Page layout (16:9)
| Area | Visual | Fields |
|---|---|---|
| Top row | 5 **Card** visuals | Total Employees, Attrition Count, Attrition Rate, Avg Monthly Income, Avg Attendance |
| Left | **Clustered bar** | Axis: `Department`, Values: `Attrition Rate` (sort descending) |
| Middle | **Column chart** | Axis: `Income Band`, Values: `Attrition Rate` |
| Right | **Donut** | Legend: `Attrition`, Values: `Total Employees` |
| Lower left | **Line and column** | Axis: `Experience Band`, Columns: `Total Employees`, Line: `Attrition Rate` |
| Lower middle | **Column chart** | Axis: `Attendance Band`, Values: `Attrition Rate` |
| Lower right | **Table** | `EmployeeID`, `Department`, `JobRole`, `RiskScore`, `RiskBand` (top N filter: 15 by `RiskScore`) |
| Left side | **Slicers** | `Department`, `JobRole`, `Gender`, `OverTime` |

Extras:
- Add **conditional formatting** (Data bars / background colour) on `RiskScore`: teal for low, amber mid, coral high.
- Add a **Gauge** for `Attrition Rate` with a target of your goal (for example 10%).
- Use **Bookmarks** and **Buttons** to switch between *Overview* and *Risk* pages.
- Turn on **Drill-through** from `Department` to a detail page listing employees.

## 6. Key insights to highlight
- Attrition rate compared with the company average (`Variance vs Company`).
- Overtime vs non-overtime attrition.
- Income gap between leavers and stayers.
- Departments or bands with the highest risk.
- Count of high-risk employees to target with retention plans.

## 7. Publish
**Home > Publish** to the Power BI Service (free work/school account needed). Pin visuals to a dashboard and set a scheduled refresh if the CSV is updated regularly.
