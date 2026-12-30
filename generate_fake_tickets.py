"""
Generate a FAKE, messy Zendesk-style ticket export for a school-bus software company,
plus a separate answer key (the "correct" labels) used later to measure AI accuracy.

All names, phone numbers, emails, addresses, schools and districts are invented.
Week covered: Mon 14 Sep - Fri 18 Sep 2026 (back-to-school surge).
"""
import csv
import random
from datetime import datetime, timedelta

random.seed()   # a new week of tickets on every run (was seed(42): the same tickets every time)

# ---------- Fake building blocks ----------
FIRST = ["Emma", "Liam", "Olivia", "Noah", "Ava", "Ethan", "Sophia", "Mason", "Mia", "Lucas",
         "Amelia", "Logan", "Harper", "Aiden", "Ella", "Jack", "Zoe", "Caleb", "Lily", "Owen"]
LAST = ["Johnson", "Martinez", "Nguyen", "Brooks", "Patel", "Kowalski", "Reed", "Okafor",
        "Hughes", "Delgado", "Foster", "Lindqvist", "Carter", "Moreau", "Bennett", "Singh"]
STREETS = ["Maple St", "Oak Ridge Dr", "Willow Ln", "Cedar Ave", "Birchwood Ct", "Elm Park Rd",
           "Pine Hollow Way", "Juniper Blvd", "Aspen Cir", "Chestnut St"]
SCHOOLS = ["Lincoln Elementary", "Riverside Middle", "Hillcrest High", "Brookfield Elementary",
           "Westview Middle", "Pinecrest Elementary", "Lakeside High"]
# Each district appears with inconsistent spellings (cleaning exercise)
DISTRICTS = {
    "Maple Valley School District": ["Maple Valley School District", "Maple Valley SD", "maple valley sd ", "MAPLE VALLEY SCHOOL DIST."],
    "Riverbend County Schools": ["Riverbend County Schools", "Riverbend Cty Schools", "riverbend county schools", "Riverbend County"],
    "Northgate Unified": ["Northgate Unified", "Northgate USD", "northgate unified ", "Northgate Unified SD"],
    "Cedar Plains ISD": ["Cedar Plains ISD", "Cedar Plains Independent School District", "cedar plains isd"],
    "Harbor Point Public Schools": ["Harbor Point Public Schools", "Harbor Pt Public Schools", "harbor point ps"],
}
AGENTS = ["Ayesha K.", "Daniel M.", "Priya S.", "Tom W.", "Bilal R.", ""]

def person():
    return f"{random.choice(FIRST)} {random.choice(LAST)}"

def phone():
    return f"555-{random.randint(200, 899)}-{random.randint(1000, 9999)}"

def address():
    return f"{random.randint(10, 9800)} {random.choice(STREETS)}"

# ---------- Ticket templates ----------
# Each template: (subject, body, category, urgency, sentiment, team, requester_role)
# Placeholders get filled with fake details. {student}/{phone}/{addr}/{email}/{parent} = PII.
T = [
    # --- Late / missed bus (safety-sensitive) ---
    ("bus never came!!", "hi this is {parent}, bus {bus} never showed up at the {street} stop this morning and my son {student} (grade {grade}) waited {mins} mins in the cold. nobody answered the transportation line. call me {phone}", "Late or missed bus", "High", "Angry", "Dispatch Support", "Parent"),
    ("Student left at wrong stop", "Bus {bus} dropped {student} at the wrong stop this afternoon, about 6 blocks from home ({addr}). She is in grade {grade}. This is not acceptable, I need to know what happened. {phone}", "Late or missed bus", "High", "Angry", "Dispatch Support", "Parent"),
    ("Bus {bus} running late every day", "Bus {bus} to {school} has been 15-20 minutes late every morning this week. Kids are missing breakfast. Can someone look at the route timing?", "Late or missed bus", "Medium", "Frustrated", "Routing Support", "School staff"),
    ("Late bus - no alert sent", "Our bus was {mins} minutes late today but the app never sent a delay notification. What is the point of the alerts if they dont work? - {parent}", "Late or missed bus", "Medium", "Frustrated", "Dispatch Support", "Parent"),
    ("URGENT child not on bus", "Dispatcher here. Parent reports {student} did not get off bus {bus} at {street}. Driver says student boarded. Need ridership scan log for route {route} ASAP.", "Late or missed bus", "High", "Neutral", "Dispatch Support", "Dispatcher"),

    # --- Route / stop change ---
    ("Request to change stop", "We moved to {addr} last week. Can {student}'s bus stop be changed to the closest stop on the new street? Thanks, {parent}", "Route or stop change", "Medium", "Neutral", "Routing Support", "Parent"),
    ("Route change not showing in portal", "I updated route {route} on Friday (removed the {street} stop) but parents are still seeing the old stop in the portal and the app. How long does the sync take?", "Route or stop change", "Medium", "Frustrated", "Routing Support", "Planner"),
    ("Need help merging two routes", "We are short 3 drivers this month. Can you walk me through combining routes {route} and {route2} in BusPlanner Pro without losing the student assignments?", "Route or stop change", "Medium", "Neutral", "Routing Support", "Planner"),
    ("stop is unsafe", "The new stop at {street} has no sidewalk and kids are standing on a busy road. Please move it. My daughter {student} is in grade {grade}. {email}", "Route or stop change", "High", "Worried", "Routing Support", "Parent"),

    # --- Parent app / portal login ---
    ("cant log in", "I cant log into the parent app, it says invalid student ID. I tried 5 times. My email is {email}", "Parent app or portal login", "Low", "Frustrated", "Parent App Support", "Parent"),
    ("Password reset email not arriving", "Requested a password reset 3 times, no email. Checked spam. Account email {email}. Please help, I want to track the bus.", "Parent app or portal login", "Low", "Frustrated", "Parent App Support", "Parent"),
    ("App shows wrong child", "When I log in the app shows a different student, not my kid. I don't want to see someone else's child info! {phone}", "Parent app or portal login", "High", "Worried", "Parent App Support", "Parent"),
    ("How do I add second child to app", "I have two kids now on the bus. How do I add my younger one {student} to my existing parent account?", "Parent app or portal login", "Low", "Neutral", "Parent App Support", "Parent"),

    # --- GPS / tracking ---
    ("GPS not updating", "Live map has not updated for bus {bus} since 6:50am. Dispatch can't see where it is. Other buses look fine.", "GPS or tracking issue", "High", "Neutral", "GPS & Hardware", "Dispatcher"),
    ("All buses offline on map", "None of our buses are showing on the live map this morning. We are flying blind during the morning run. Please call dispatch at {phone} immediately.", "GPS or tracking issue", "High", "Angry", "GPS & Hardware", "Dispatcher"),
    ("Bus location in app is wrong", "The app showed bus {bus} at my stop but it was actually 10 min away. I sent my kid outside early for nothing.", "GPS or tracking issue", "Medium", "Frustrated", "GPS & Hardware", "Parent"),
    ("Planned vs actual report gaps", "The planned vs actual report for route {route} has gaps between 7:10 and 7:35 every day. Is the GPS device on that bus failing?", "GPS or tracking issue", "Medium", "Neutral", "GPS & Hardware", "Planner"),

    # --- Student assignment ---
    ("New student needs bus", "New enrollment: {student}, grade {grade}, address {addr}, attending {school}. Please advise how to assign to a route, the address is not found in the map.", "Student assignment", "Medium", "Neutral", "Routing Support", "School staff"),
    ("Student with wheelchair", "We have a new student {student} who uses a wheelchair and needs a lift-equipped bus from {addr}. How do we flag the accommodation in the system?", "Student assignment", "Medium", "Neutral", "Routing Support", "School staff"),
    ("Address change not saved", "I changed {student}'s address to {addr} in the student record but the route assignment still shows the old address. Bug?", "Student assignment", "Medium", "Frustrated", "Routing Support", "Planner"),
    ("custody - two addresses", "{student} lives with mom Mon-Wed and dad Thu-Fri. Can the bus pick up from {addr} on some days and a different address on others?", "Student assignment", "Low", "Neutral", "Routing Support", "Parent"),

    # --- Driver tablet / inspections ---
    ("Tablet won't sync inspections", "Drivers completed pre-trip inspections on the tablets but nothing is showing in the fleet dashboard since Monday.", "Driver tablet or inspections", "Medium", "Frustrated", "GPS & Hardware", "Dispatcher"),
    ("Driver can't log into tablet", "Driver on bus {bus} cannot log into the tablet, keeps saying session expired. He has a route in 20 min.", "Driver tablet or inspections", "High", "Neutral", "GPS & Hardware", "Dispatcher"),
    ("How to add new inspection item", "We want to add a check for the stop-arm camera to the pre-trip checklist. Where do I edit the inspection template?", "Driver tablet or inspections", "Low", "Neutral", "General Support", "Planner"),

    # --- Field trips ---
    ("Field trip approval stuck", "Field trip request for {school} grade {grade} to the science museum is stuck at 'pending approval' for a week. Trip is next Thursday.", "Field trip", "Medium", "Frustrated", "General Support", "School staff"),
    ("Field trip cost report", "Is there a way to export field trip costs by school for last month? Finance is asking.", "Field trip", "Low", "Neutral", "General Support", "Planner"),

    # --- Reports / data ---
    ("Ridership report export error", "Ridership report export to Excel gives an error 'timeout' every time for the full district. Smaller schools work.", "Reports or data export", "Low", "Frustrated", "General Support", "Planner"),
    ("Need state reporting numbers", "State transportation report is due on the 30th. Which report gives eligible riders by school and distance?", "Reports or data export", "Medium", "Neutral", "General Support", "Director"),

    # --- Billing / contract ---
    ("Invoice question", "Our invoice for the GPS+ module shows 120 buses but we only have 104 active. Can you correct it?", "Billing or contract", "Low", "Neutral", "Account Management", "Director"),
    ("Renewal pricing", "Our contract renews in January. Who can I talk to about adding the Dispatch module and what it costs?", "Billing or contract", "Low", "Positive", "Account Management", "Director"),

    # --- How-to / positive / other ---
    ("Thank you!", "Just wanted to say thanks to the support team for fixing our routing issue so fast last week. Back to school went smoothly.", "Other or general question", "Low", "Positive", "General Support", "Director"),
    ("Training for new dispatcher", "We hired a new dispatcher. Is there a BusPlanner Academy course for the Dispatch module?", "Other or general question", "Low", "Positive", "General Support", "Director"),
    ("Change the color of alerts?", "Is it possible to change how delayed buses are color-coded on the dispatch screen? Our team finds yellow hard to see.", "Other or general question", "Low", "Neutral", "General Support", "Dispatcher"),
]

PII_KEYS = ["{student}", "{parent}", "{phone}", "{addr}", "{email}"]

# Category weights: back-to-school week = lots of late bus, route, login, assignment tickets
CAT_WEIGHT = {
    "Late or missed bus": 22, "Route or stop change": 18, "Parent app or portal login": 16,
    "GPS or tracking issue": 12, "Student assignment": 12, "Driver tablet or inspections": 6,
    "Field trip": 4, "Reports or data export": 4, "Billing or contract": 3, "Other or general question": 3,
}

def fill(text, ctx):
    return text.format(**ctx)

def make_ctx():
    s_first, s_last = random.choice(FIRST), random.choice(LAST)
    p_first, p_last = random.choice(FIRST), random.choice(LAST)
    return {
        "student": f"{s_first} {s_last}",
        "parent": f"{p_first} {p_last}",
        "phone": phone(),
        "addr": address(),
        "email": f"{p_first.lower()}.{p_last.lower()}{random.randint(1, 99)}@example.com",
        "street": random.choice(STREETS),
        "school": random.choice(SCHOOLS),
        "bus": random.randint(3, 88),
        "route": f"R-{random.randint(100, 450)}",
        "route2": f"R-{random.randint(100, 450)}",
        "grade": random.randint(1, 11),
        "mins": random.choice([20, 25, 30, 35, 40, 45]),
    }

# SLA targets for first response (hours) by TRUE urgency
SLA_HOURS = {"High": 1, "Medium": 4, "Low": 8}

def fmt_date(dt):
    """Messy, inconsistent date formats like a real multi-source export."""
    style = random.choices([0, 1, 2, 3], weights=[50, 25, 15, 10])[0]
    if style == 0:
        return dt.strftime("%Y-%m-%d %H:%M")
    if style == 1:
        return dt.strftime("%m/%d/%Y %I:%M %p").lstrip("0")
    if style == 2:
        return dt.strftime("%d-%b-%Y %H:%M")
    return dt.strftime("%Y-%m-%dT%H:%M:%S")

CHANNELS = {"Phone": ["Phone", "phone", "PHONE"], "Email": ["Email", "email", "E-mail"],
            "Chat": ["Chat", "chat"], "Web form": ["Web Form", "webform", "Web form"]}
ROLE_CHANNEL = {"Parent": ["Web form", "Email", "Phone"], "Dispatcher": ["Phone", "Chat"],
                "Planner": ["Email", "Chat", "Web form"], "School staff": ["Email", "Phone"],
                "Director": ["Email"]}

week_start = datetime(2026, 9, 14)  # Monday
rows, key = [], []
by_cat = {}
for t in T:
    by_cat.setdefault(t[2], []).append(t)

N = 150
for i in range(N):
    cat = random.choices(list(CAT_WEIGHT), weights=list(CAT_WEIGHT.values()))[0]
    subj, body, cat, urg, sent, team, role = random.choice(by_cat[cat])
    ctx = make_ctx()
    has_pii = any(k in body or k in subj for k in PII_KEYS)

    # Monday spike + morning peak (school run)
    day = random.choices(range(5), weights=[34, 20, 17, 15, 14])[0]
    hour = random.choices([6, 7, 8, 9, 10, 11, 12, 13, 14, 15, 16, 17],
                          weights=[6, 16, 12, 7, 6, 5, 5, 6, 9, 12, 9, 7])[0]
    created = week_start + timedelta(days=day, hours=hour, minutes=random.randint(0, 59))

    # First response: route-change & student-assignment tickets are the slow bottleneck
    slow = cat in ("Route or stop change", "Student assignment")
    base = {"High": 0.45, "Medium": 2.0, "Low": 4}[urg]
    resp_h = max(0.05, random.gauss(base * (1.9 if slow else 1.0), base * 0.5))
    if day == 0:
        resp_h *= 1.3  # Monday overload
    first_resp = created + timedelta(hours=resp_h)

    status = random.choices(["Solved", "Pending", "Open"], weights=[78, 12, 10])[0]
    solved = first_resp + timedelta(hours=random.uniform(0.5, 30)) if status == "Solved" else None
    if status == "Open" and random.random() < 0.5:
        first_resp = None  # never responded yet

    breached = first_resp is None or (first_resp - created).total_seconds() / 3600 > SLA_HOURS[urg]

    # CSAT (1-5) only on some solved tickets; worse when SLA breached
    csat = ""
    if status == "Solved" and random.random() < 0.45:
        mean = 2.4 if breached else 4.2
        if sent == "Angry":
            mean -= 0.6
        csat = str(min(5, max(1, round(random.gauss(mean, 0.9)))))
    elif status == "Solved" and random.random() < 0.1:
        csat = "N/A"

    # Agent-entered priority is unreliable (often blank or wrong) - that's why we need AI triage
    agent_prio = random.choices([{"High": "Urgent", "Medium": "Normal", "Low": "Low"}[urg], "Normal", "", "high", "low"],
                                weights=[45, 25, 20, 5, 5])[0]

    district_clean = random.choice(list(DISTRICTS))
    tid = 48210 + i
    rows.append({
        "Ticket ID": tid,
        "Created": fmt_date(created),
        "Subject": fill(subj, ctx),
        "Description": fill(body, ctx),
        "Requester": ctx["parent"] if role == "Parent" else person(),
        "Requester Email": ctx["email"] if role == "Parent" else f"{random.choice(FIRST).lower()}.{random.choice(LAST).lower()}@{district_clean.split()[0].lower()}schools.example.org",
        "District": random.choice(DISTRICTS[district_clean]),
        "Channel": random.choice(CHANNELS[random.choice(ROLE_CHANNEL[role])]),
        "Priority": agent_prio,
        "Status": status,
        "Assignee": random.choice(AGENTS) if first_resp else "",
        "First Response": fmt_date(first_resp) if first_resp else "",
        "Solved": fmt_date(solved) if solved else "",
        "CSAT": csat,
    })
    key.append({
        "Ticket ID": tid, "true_category": cat, "true_urgency": urg, "true_sentiment": sent,
        "true_team": team, "requester_role": role, "has_pii": "Yes" if has_pii else "No",
        "district_clean": district_clean, "duplicate_of": "",
    })

# Add 8 duplicates (same person submitting twice a few minutes apart) - cleaning exercise
for j in range(8):
    src_idx = random.randrange(N)
    dup = dict(rows[src_idx])
    tid = 48210 + N + j
    dup["Ticket ID"] = tid
    dup["Status"] = "Open"
    dup["Assignee"] = ""
    dup["First Response"] = ""
    dup["Solved"] = ""
    dup["CSAT"] = ""
    rows.append(dup)
    k = dict(key[src_idx])
    k["Ticket ID"] = tid
    k["duplicate_of"] = rows[src_idx]["Ticket ID"]
    key.append(k)

# Shuffle like a real export, and sprinkle a few stray spaces
order = list(range(len(rows)))
random.shuffle(order)
rows = [rows[i] for i in order]
key = [key[i] for i in order]
for r in rows:
    if random.random() < 0.08:
        r["Subject"] = "  " + r["Subject"] + " "

with open("zendesk_export_week38_FAKE.csv", "w", newline="", encoding="utf-8") as f:
    w = csv.DictWriter(f, fieldnames=list(rows[0]))
    w.writeheader()
    w.writerows(rows)

with open("answer_key_FAKE.csv", "w", newline="", encoding="utf-8") as f:
    w = csv.DictWriter(f, fieldnames=list(key[0]))
    w.writeheader()
    w.writerows(sorted(key, key=lambda x: x["Ticket ID"]))

print(f"Wrote {len(rows)} tickets ({N} unique + 8 duplicates)")
