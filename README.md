# Conference Management Analytics Dashboard

Admin-side analytics for a role-based conference management system (registrations,
abstract submissions, reviewer assignments, workshops, certificates).

**All data is synthetic** (generated with Faker). No real participants or client data.

**Stack:** Python, pandas, SQLAlchemy, MySQL, Streamlit, Plotly, openpyxl

## What it shows
- KPIs: registrations, authors submitted/accepted, acceptance rate
- Registrations per month (with cumulative trend), delegate types, top countries
- Abstract status and acceptance rate per sub-theme
- Reviewer workload and completion rate
- Pre-conference / workshop demand
- One-command Excel report

## Setup
```bash
python -m venv venv && venv\Scripts\activate      # Mac/Linux: source venv/bin/activate
pip install -r requirements.txt
mysql -u root -p -e "CREATE DATABASE conf_analytics_demo"
mysql -u root -p conf_analytics_demo < schema.sql
cp .env.example .env                               # then put your DB password in .env
python generate_data.py                            # fills demo DB with fake data
streamlit run app.py                               # dashboard
python report.py 2026                              # Excel report (omit year for all)
```

## Project layout
| File | Purpose |
|---|---|
| `schema.sql` | Table structure (no data) |
| `generate_data.py` | Synthetic data generator (refuses to run unless DB name ends in `_demo`) |
| `analytics.py` | SQL queries + pandas analysis |
| `app.py` | Streamlit dashboard |
| `report.py` | Automated Excel report |

## What I learned
(Write 3 or 4 honest lines here: joins on string codes, handling status codes, pandas date handling, etc.)
