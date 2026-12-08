"""Generate an Excel report: python report.py [year]  (0 or empty = all years)"""
import sys
from datetime import date
import pandas as pd
import analytics as an

year = int(sys.argv[1]) if len(sys.argv) > 1 else 0
name = f"conference_report_{year or 'all'}_{date.today()}.xlsx"

with pd.ExcelWriter(name) as w:
    an.kpis(year).to_frame("value").to_excel(w, sheet_name="Summary")
    an.registrations_by_month(year).to_excel(w, sheet_name="Registrations", index=False)
    an.abstract_status(year).to_excel(w, sheet_name="Abstract status", index=False)
    an.acceptance_by_subtheme(year).to_excel(w, sheet_name="Acceptance", index=False)
    an.reviewer_workload(year).to_excel(w, sheet_name="Reviewers", index=False)
    an.course_demand(year).to_excel(w, sheet_name="Courses", index=False)
print("Created", name)
