"""All SQL + pandas analysis in one place; used by the dashboard and the report."""
import pandas as pd
from db import run

# ASSUMED status meanings: change these to match your real application logic
ABSTRACT_STATUS = {0: "Pending", 1: "Accepted", 2: "Rejected"}
REVIEW_STATUS = {0: "Not reviewed", 1: "Reviewed"}
YEAR = "(:year = 0 OR r.year = :year)"  # year=0 means all years


def kpis(year=0):
    return run(f"""
        SELECT
          (SELECT COUNT(*) FROM registration r WHERE {YEAR}) AS registered,
          (SELECT COUNT(DISTINCT a.registration_id) FROM abstract a
             JOIN registration r ON r.registration_code = a.registration_id WHERE {YEAR}) AS submitted,
          (SELECT COUNT(DISTINCT a.registration_id) FROM abstract a
             JOIN registration r ON r.registration_code = a.registration_id
             WHERE a.status = 1 AND {YEAR}) AS accepted
    """, year=year).iloc[0]


def registrations_by_month(year=0):
    df = run(f"""SELECT DATE_FORMAT(r.created_on, '%Y-%m') AS month, COUNT(*) AS registrations
                 FROM registration r WHERE {YEAR} GROUP BY month ORDER BY month""", year=year)
    df["cumulative"] = df["registrations"].cumsum()  # pandas
    return df


def delegate_types(year=0):
    return run(f"""SELECT r.type_of_delegate AS delegate_type, COUNT(*) AS total
                   FROM registration r WHERE {YEAR} GROUP BY r.type_of_delegate ORDER BY total DESC""", year=year)


def top_countries(year=0, n=10):
    return run(f"""SELECT r.country, COUNT(*) AS total FROM registration r
                   WHERE {YEAR} GROUP BY r.country ORDER BY total DESC LIMIT {int(n)}""", year=year)


def abstract_status(year=0):
    df = run(f"""SELECT a.status, COUNT(*) AS total FROM abstract a
                 JOIN registration r ON r.registration_code = a.registration_id
                 WHERE {YEAR} GROUP BY a.status""", year=year)
    df["status"] = df["status"].map(ABSTRACT_STATUS)
    return df


def acceptance_by_subtheme(year=0):
    df = run(f"""SELECT a.sub_theme, COUNT(*) AS submitted, SUM(a.status = 1) AS accepted
                 FROM abstract a JOIN registration r ON r.registration_code = a.registration_id
                 WHERE {YEAR} GROUP BY a.sub_theme""", year=year)
    df["acceptance_rate_%"] = (df["accepted"] / df["submitted"] * 100).round(1)
    return df.sort_values("acceptance_rate_%", ascending=False)


def reviewer_workload(year=0):
    df = run(f"""SELECT rv.name AS reviewer, COUNT(*) AS assigned, SUM(ar.status = 1) AS completed
                 FROM assign_reviewer ar JOIN reviewer rv ON rv.reviewer_code = ar.reviewer_id
                 JOIN registration r ON r.registration_code = ar.registration_id
                 WHERE {YEAR} GROUP BY rv.reviewer_code, rv.name""", year=year)
    df["completion_%"] = (df["completed"] / df["assigned"] * 100).round(1)
    return df.sort_values("assigned", ascending=False)


def course_demand(year=0):
    return run(f"""SELECT c.course_type, c.course_topic, COUNT(*) AS enrolled
                   FROM course_registration c JOIN registration r ON r.registration_code = c.user_id
                   WHERE {YEAR} GROUP BY c.course_type, c.course_topic ORDER BY enrolled DESC""", year=year)


def years():
    return run("SELECT DISTINCT year FROM registration ORDER BY year")["year"].tolist()
