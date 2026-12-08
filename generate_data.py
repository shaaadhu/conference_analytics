"""Fill the DEMO database with synthetic conference data (no real people)."""
import random
from datetime import datetime, timedelta

from faker import Faker
from sqlalchemy import text

from db import engine

fake = Faker("en_IN")
random.seed(42)
Faker.seed(42)

# Safety guard: never run this against a real database
db_name = engine.url.database or ""
assert db_name.endswith("_demo"), f"Refusing to run on '{db_name}'. Use a database ending in _demo."

SUBTHEMES = ["Digital Dentistry", "Oral Medicine", "Public Health", "Implantology",
             "Pediatric Dentistry", "Endodontics", "Orthodontics", "Medical Education"]
TYPES = ["Oral Presentation", "Poster Presentation", "Podium Lecture", "E-Poster"]
CATEGORIES = ["Research", "Case Report", "Review"]
DELEGATES = ["Student", "Faculty", "Practitioner", "International"]
COUNTRIES = ["India"] * 12 + ["UAE", "Saudi Arabia", "Nepal", "Sri Lanka", "UK", "Malaysia"]
CERT_TYPES = ["participation", "presenter", "reviewer"]
COURSES = [("PC1", "Digital Smile Design", "preconference"), ("PC2", "Research Methodology", "preconference"),
           ("WS1", "Rotary Endodontics", "workshop"), ("WS2", "Implant Planning", "workshop"),
           ("WS3", "Scientific Writing", "workshop")]
YEARS = [2024, 2025, 2026]


def rand_dt(year):
    return datetime(year, 1, 1) + timedelta(days=random.randint(0, 270), hours=random.randint(8, 20),
                                            minutes=random.randint(0, 59))


def insert(conn, table, rows):
    if not rows:
        return
    cols = ", ".join(f"`{c}`" for c in rows[0])
    vals = ", ".join(f":{c}" for c in rows[0])
    conn.execute(text(f"INSERT INTO `{table}` ({cols}) VALUES ({vals})"), rows)


with engine.begin() as conn:
    conn.execute(text("SET FOREIGN_KEY_CHECKS=0"))
    for t in ["abstract", "assign_reviewer", "certificate_generated", "chairperson_appointments",
              "chairperson_session_scores", "course_registration", "registration", "reviewer",
              "subthemes", "presentation_types", "presentation_categories"]:
        conn.execute(text(f"TRUNCATE TABLE `{t}`"))
    conn.execute(text("SET FOREIGN_KEY_CHECKS=1"))

    insert(conn, "subthemes", [dict(name=n, code=f"ST{i}", subtheme_group="MAIN", sort_order=i, is_active=1)
                               for i, n in enumerate(SUBTHEMES, 1)])
    insert(conn, "presentation_types", [dict(name=n, code=f"PT{i}", sort_order=i, is_active=1)
                                        for i, n in enumerate(TYPES, 1)])
    insert(conn, "presentation_categories", [dict(name=n, code=f"PC{i}", sort_order=i, is_active=1)
                                             for i, n in enumerate(CATEGORIES, 1)])

    # Reviewers
    reviewers = [dict(reviewer_code=f"REV{i:03d}", name=fake.name(), phone_number=fake.phone_number(),
                      email=fake.email(), designation=random.choice(["Professor", "Reader", "Lecturer"]),
                      institution=fake.company(), address=fake.city(), review_type="abstract",
                      created_by="admin", created_on=str(datetime(2024, 1, 5)), status=1, flag=0)
                 for i in range(1, 21)]
    insert(conn, "reviewer", reviewers)

    # Registrations
    regs, n = [], 0
    for year in YEARS:
        for _ in range(random.randint(110, 160)):
            n += 1
            regs.append(dict(
                registration_code=f"REG{year}-{n:04d}", honorofic=random.choice(["Dr.", "Mr.", "Ms."]),
                full_name=fake.name(), age=str(random.randint(21, 65)),
                gender=random.choice(["Male", "Female"]), type_of_delegate=random.choice(DELEGATES),
                designation=random.choice(["Student", "Lecturer", "Professor", "Private Practitioner"]),
                college_name=fake.company(), university_name=fake.company(), full_address=fake.address(),
                city=fake.city(), state=fake.state(), country=random.choice(COUNTRIES), pincode=fake.postcode(),
                email=fake.email(), phone_number=fake.phone_number(),
                pre_conference=random.choice(["Yes", "No"]), podium_lecture=None, type_preconference=None,
                scientific_presentation=random.choices(["Yes", "No"], weights=[55, 45])[0],
                status=random.choices([0, 1], weights=[15, 85])[0], flag=0, year=year,
                created_on=rand_dt(year)))
    insert(conn, "registration", regs)

    # Abstracts + reviewer assignments
    abstracts, assigns, a_n = [], [], 0
    for r in regs:
        if r["scientific_presentation"] != "Yes":
            continue
        a_n += 1
        abstracts.append(dict(
            registration_id=r["registration_code"], abstract_id=f"ABS{r['year']}-{a_n:04d}",
            sub_theme=random.choice(SUBTHEMES), type_of_presentation=random.choice(TYPES),
            category_presentation=random.choice(CATEGORIES), paper_title=fake.sentence(nb_words=6),
            keywords=", ".join(fake.words(3)), paper_abstract=fake.paragraph(nb_sentences=5),
            created_by=r["registration_code"],
            created_on=str(r["created_on"] + timedelta(days=random.randint(1, 30))),
            status=random.choices([0, 1, 2], weights=[20, 55, 25])[0], flag=0,
            session_name=f"Session {random.randint(1, 10)}"))
        for rev in random.sample(reviewers, random.randint(1, 2)):
            assigns.append(dict(registration_id=r["registration_code"], abstract_id=abstracts[-1]["abstract_id"],
                                reviewer_id=rev["reviewer_code"], comments=None,
                                status=random.choices([0, 1], weights=[25, 75])[0], flag=0, year=r["year"]))
    insert(conn, "abstract", abstracts)
    insert(conn, "assign_reviewer", assigns)

    # Courses
    cr = []
    for r in regs:
        if r["pre_conference"] == "Yes":
            c = random.choice(COURSES)
            cr.append(dict(course_id=c[0], course_topic=c[1], course_type=c[2],
                           submitted_at=r["created_on"] + timedelta(days=random.randint(0, 20)),
                           user_id=r["registration_code"]))
    seen, uniq = set(), []
    for row in cr:
        k = (row["user_id"], row["course_type"], row["course_id"])
        if k not in seen:
            seen.add(k)
            uniq.append(row)
    insert(conn, "course_registration", uniq)

    # Certificates
    certs = [dict(registration_code=r["registration_code"], certificate_type="participation",
                  generated_by="admin", generated_date=r["created_on"] + timedelta(days=200))
             for r in regs if r["status"] == 1]
    insert(conn, "certificate_generated", certs)

    # Chairperson appointments + scores (2026 only, to keep it small)
    appts, chair_pool = [], random.sample([r for r in regs if r["year"] == 2026], 20)
    for sid in range(1, 11):
        for r in random.sample(chair_pool, 2):
            appts.append(dict(registration_id=r["registration_code"], session_id=sid, assigned_by="admin",
                              status=random.choice(["pending", "accepted", "accepted", "rejected"]),
                              appointed_at=datetime(2026, 8, 1), responded_at=datetime(2026, 8, 5)))
    seen, appts = set(), [a for a in appts if not ((a["registration_id"], a["session_id"]) in seen
                                                    or seen.add((a["registration_id"], a["session_id"])))]
    insert(conn, "chairperson_appointments", appts)

print(f"Done. {len(regs)} registrations, {len(abstracts)} abstracts, {len(assigns)} assignments.")
