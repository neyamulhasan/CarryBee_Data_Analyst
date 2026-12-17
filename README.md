# CarryBee Express Ltd — Data Analyst Technical Assessment

End-to-end operational analytics, SQL audit, strategic workforce & budget optimization, interactive BI dashboard, executive presentation, and technical report for **CarryBee Express Ltd (Delivery - On The Go)**.

> **Privacy & Confidentiality Notice:** Raw datasets (`data/`), local SQLite database artifacts (`*.db`), and confidential assessment documents (`context/`) are excluded via `.gitignore` and are not tracked in this repository. All analytics scripts run reproducibly against local copies of the six assessment datasets placed in `data/`.

---

## Key Findings & Strategic Recommendation

1. **Hub Utilisation & Bottlenecks (Q2 & Q3):**
   - Overall 14-day delivery performance spans **25,595 attempts**, **21,078 deliveries** (82.35% attempt success), **3,042 holds**, and **1,475 returns**.
   - Three hubs exceeded the **85% planning utilisation target** in Week 2 (`20–26 Oct 2026`): **H04 Hillcrest (95.87%)**, **H03 Riverside (90.80%)**, and **H01 Greenfield (88.64%)**, while **H02 Lakeview (56.17%)** and **H05 Brookside (71.49%)** had spare capacity.
   - **H03 Riverside** accounted for **874 holds in Week 2**, of which **64.42% were agent-side** (led by *Late Dispatch*: 312 holds / 35.7%). Consequently, H03's held-order recovery rate dropped to **76.27%**, and its Week 2 cost per delivered order rose to **BDT 45.67** (vs. **BDT 26.56** at H01 and **BDT 27.62** at H04).

2. **Agent-Level Return Outliers (Q5):**
   - Three agents with >30 days tenure exceeded the 15% return threshold, all concentrated in **H05 Brookside**: **A1045 Belis Rowntree (26.93%)**, **A1046 Coris Halvorsen (21.98%)**, and **A1047 Wenian Vantell (17.43%)** (plus newly joined **A1050 Orel Pelham** at **22.75%** with 20 days tenure).

3. **Forecast Staffing & Hiring Decision (Q7 & Q8):**
   - With **62 active agents** after Week 1 attrition (standard target: **238 attempts/agent/week** at 85% utilisation), peak Forecast Week 3 shows a **net deficit of only +1 agent** (63 required vs. 62 available), driven by localized shortages (`H01 +2`, `H04 +2`, `H03 +1`) offset by surpluses (`H02 -3`, `H05 -1`).
   - Hiring all 8 requested Fixed agents would cost **BDT 175,200** in Month 1—exceeding the **BDT 70,000** budget by **BDT 105,200** and leaving H02/H05 overstaffed.

4. **Recommended Allocation — Strategy A (`BDT 62,800` Total / `BDT 7,200` Reserve):**
   - **Reassign 2 surplus agents (`H02 -> H01`)**: `BDT 4,000` one-time transfer cost (eliminates H01's peak gap).
   - **Hire 2 Fixed Salary agents for `H04 Hillcrest`**: `BDT 43,800` (`BDT 10,000` one-time + `BDT 33,800` Month-1 salary; Fixed beats Variable above 25.0 deliveries/day, and H04 averages **30.88** deliveries/worked agent-day).
   - **Launch H03 Hold Reduction Programme**: `BDT 15,000` one-time SOP/dispatch intervention to cut agent-side holds rather than over-hiring; delivers **BDT 16,369** (conservative W3–W4) to **BDT 24,471** (linear ramp) Month-1 savings and **BDT 32,572/month** steady-state savings.
   - **Zero-cost coaching at H05 Brookside**: Targeted quality coaching for the high-return cohort (~BDT 20,000+/month return-loss reduction potential).

---

## Technologies Used

- **SQL & Relational Modeling:** MySQL 8.0 (primary deliverable syntax) & SQLite 3 (local reproducible validation engine)
- **Analytics & Cross-Verification:** Python 3, `pandas`, `sqlite3`
- **Interactive Dashboards:**
  - **Streamlit + Plotly** (`dashboard/app.py`) for rich local analytical exploration
  - **Static Plotly.js HTML** (`docs/index.html`) for public zero-login hosting via GitHub Pages
- **Reporting & Visualization:** `matplotlib`, `reportlab`, `python-pptx`

---

## Project Structure

```text
CarryBee_Data_Analyst/
├── .gitignore
├── README.md
├── sql/
│   ├── 00_schema_mysql.sql               # MySQL 8.0 DDL schema & constraints
│   ├── 00_schema.sql                     # SQLite DDL schema used for local builds
│   └── 01_analysis_mysql.sql             # Complete Q1–Q7 analytical queries (MySQL 8.0)
├── src/
│   ├── build_db.py                       # Builds & validates local SQLite database from CSVs
│   ├── verify_sql.py                     # Cross-checks Q1–Q7 SQL results vs. pure Python CSV logic
│   ├── strategic_analysis.py             # Models Q8 hiring options, Q9 budget allocation, Q10 risks
│   ├── prepare_dashboard_data.py         # Exports aggregated non-PII JSON for dashboards
│   ├── build_static_dashboard.py         # Generates standalone public docs/index.html dashboard
│   ├── generate_charts.py                # Generates 300-DPI executive charts in reports/charts/
│   ├── generate_slides.py                # Builds 8-slide PowerPoint deck
│   └── generate_final_pdf.py             # Compiles final 19-page technical PDF report
├── dashboard/
│   ├── app.py                            # Interactive 3-tab Streamlit + Plotly dashboard
│   ├── dashboard_data.json               # Pre-aggregated non-PII operational metrics
│   └── requirements.txt                  # Dashboard Python dependencies
├── docs/
│   └── index.html                        # Zero-login interactive web dashboard (GitHub Pages)
└── reports/
    ├── CarryBee_Data_Analyst_Report.pdf  # Final technical report (editable SQL, analysis, screenshots)
    ├── CarryBee_Executive_Presentation.pptx  # 8-slide executive deck for Head of Operations
    ├── charts/                           # 8 publication-ready PNG figures
    └── screenshots/                      # Rendered dashboard view captures
```

---

## Setup Instructions

1. **Clone the repository and create a Python virtual environment:**
   ```bash
   git clone https://github.com/neyamulhasan/CarryBee_Data_Analyst.git
   cd CarryBee_Data_Analyst
   python3 -m venv .venv
   source .venv/bin/activate
   pip install -r dashboard/requirements.txt
   pip install matplotlib reportlab python-pptx
   ```

2. **Place assessment CSV datasets in `data/`** (not committed to Git):
   - `hubs.csv`, `agents.csv`, `orders.csv`, `order_logs.csv`, `agent_salary.csv`, `costs.csv`, `rules.csv`, `volume_forecast.csv`.

---

## How to Execute SQL Analysis

### Option A — MySQL 8.0 (Primary Assessment Dialect)
1. Initialize the database schema using [`sql/00_schema_mysql.sql`](sql/00_schema_mysql.sql) and load the CSV datasets into the normalized tables.
2. Run [`sql/01_analysis_mysql.sql`](sql/01_analysis_mysql.sql) in MySQL 8.0 Workbench or CLI to execute Questions Q1–Q7.

### Option B — Local Automated SQLite Build & Python Verification
Rebuild the local SQLite warehouse and verify 100% parity between SQL queries and independent CSV calculations:
```bash
.venv/bin/python src/build_db.py
.venv/bin/python src/verify_sql.py
.venv/bin/python src/strategic_analysis.py
```

---

## How to Run & Host the Dashboard

### 1. Local Interactive Streamlit Dashboard
```bash
.venv/bin/streamlit run dashboard/app.py
```
Features 9 live KPI cards, 8 interactive Plotly charts, Cluster/Hub/Date filters, Forecast Week toggles, Scenario comparisons (Baseline vs. Request All 8 Fixed vs. Strategy A), and conditional formatting for overloaded hubs (`>= 85%` target).

### 2. Public Zero-Login Web Dashboard (GitHub Pages)
To publish [`docs/index.html`](docs/index.html) publicly without requiring login or credentials:
1. Push the repository to GitHub (`main` branch).
2. Open **Repository Settings → Pages → Build and deployment**.
3. Set **Source** to `Deploy from a branch`, **Branch** to `main`, and **Folder** to `/docs`, then click **Save**.
4. Public URL: `https://neyamulhasan.github.io/CarryBee_Data_Analyst/`

To regenerate [`dashboard/dashboard_data.json`](dashboard/dashboard_data.json) and [`docs/index.html`](docs/index.html) after any data update:
```bash
.venv/bin/python src/prepare_dashboard_data.py
.venv/bin/python src/build_static_dashboard.py
```

---

## Deliverables

- **Final Technical PDF Report:** [`reports/CarryBee_Data_Analyst_Report.pdf`](reports/CarryBee_Data_Analyst_Report.pdf) (19 pages, editable MySQL queries, verified outputs, Q8–Q10 strategic analysis, dashboard screenshots, and public link)
- **Executive Presentation (8 Slides):** [`reports/CarryBee_Executive_Presentation.pptx`](reports/CarryBee_Executive_Presentation.pptx)
- **Interactive Dashboard Source:** [`dashboard/app.py`](dashboard/app.py) & [`docs/index.html`](docs/index.html)
- **Public Dashboard Link:** `https://neyamulhasan.github.io/CarryBee_Data_Analyst/`
