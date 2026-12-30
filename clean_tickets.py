"""
Step 5 - Clean the messy export and join Claude's labels, ready for the Excel dashboard.
No AI, no cost.

Reads:   zendesk_export_week38_FAKE.csv   (raw, messy export)
         classified_tickets.csv           (Claude's labels from step 3)
Writes:  tickets_clean.xlsx               (one clean table, one row per real ticket)

Usage:  python clean_tickets.py
"""
import re
import pandas as pd
from openpyxl.worksheet.table import Table, TableStyleInfo

raw = pd.read_csv("zendesk_export_week38_FAKE.csv", dtype={"Ticket ID": int})
ai = pd.read_csv("classified_tickets.csv", dtype={"Ticket ID": int})
start_rows = len(raw)

# ---------- 1. Fix mixed date formats ----------
for col in ["Created", "First Response", "Solved"]:
    raw[col] = pd.to_datetime(raw[col], format="mixed", errors="coerce")

# ---------- 2. Standardise text fields ----------
raw["Subject"] = raw["Subject"].str.strip()

def clean_channel(x):
    x = str(x).lower().replace("-", "").replace(" ", "")
    return {"phone": "Phone", "email": "Email", "chat": "Chat", "webform": "Web form"}.get(x, "Unknown")
raw["Channel"] = raw["Channel"].apply(clean_channel)

# District names are spelled many ways -> map on a keyword
DISTRICT_KEYWORDS = {
    "maple valley": "Maple Valley School District",
    "riverbend": "Riverbend County Schools",
    "northgate": "Northgate Unified",
    "cedar plains": "Cedar Plains ISD",
    "harbor p": "Harbor Point Public Schools",
}
def clean_district(x):
    x = re.sub(r"\s+", " ", str(x).lower().strip())
    for key, name in DISTRICT_KEYWORDS.items():
        if x.startswith(key):
            return name
    return "Unknown"
raw["District"] = raw["District"].apply(clean_district)

raw["CSAT"] = pd.to_numeric(raw["CSAT"], errors="coerce")   # "N/A" and blanks -> empty

# ---------- 3. Remove duplicates (same person, same text, same time) ----------
raw = raw.sort_values("Ticket ID")
dup_mask = raw.duplicated(subset=["Requester", "Description", "Created"], keep="first")
removed = raw.loc[dup_mask, "Ticket ID"].tolist()
raw = raw[~dup_mask]

# ---------- 4. Join Claude's labels ----------
df = raw.merge(ai[["Ticket ID", "ai_category", "ai_urgency", "ai_sentiment", "ai_team"]],
               on="Ticket ID", how="left")

# ---------- 5. SLA fields (first-response targets by urgency) ----------
SLA_HOURS = {"High": 1, "Medium": 4, "Low": 8}
df["sla_target_hours"] = df["ai_urgency"].map(SLA_HOURS)
df["hours_to_first_response"] = ((df["First Response"] - df["Created"]).dt.total_seconds() / 3600).round(2)
# No reply at all counts as a breach (the week is over, every target has passed)
df["sla_breached"] = (df["hours_to_first_response"].isna() |
                      (df["hours_to_first_response"] > df["sla_target_hours"])).astype(int)
df["weekday"] = df["Created"].dt.day_name()
df["created_hour"] = df["Created"].dt.hour

# ---------- 6. Final table ----------
df = df.rename(columns={"Ticket ID": "ticket_id", "Created": "created", "Subject": "subject",
                        "District": "district", "Channel": "channel", "Status": "status",
                        "Assignee": "assignee", "First Response": "first_response",
                        "Solved": "solved", "CSAT": "csat"})
cols = ["ticket_id", "created", "weekday", "created_hour", "subject", "district", "channel",
        "status", "assignee", "ai_category", "ai_urgency", "ai_sentiment", "ai_team",
        "first_response", "solved", "hours_to_first_response", "sla_target_hours", "sla_breached", "csat"]
df = df[cols]

# ---------- 7. Save as a formatted Excel table ----------
with pd.ExcelWriter("tickets_clean.xlsx", engine="openpyxl", datetime_format="yyyy-mm-dd hh:mm") as xl:
    df.to_excel(xl, sheet_name="Tickets", index=False)
    ws = xl.sheets["Tickets"]
    table = Table(displayName="Tickets", ref=ws.dimensions)
    table.tableStyleInfo = TableStyleInfo(name="TableStyleMedium2", showRowStripes=True)
    ws.add_table(table)
    ws.freeze_panes = "A2"
    for col in ws.columns:
        ws.column_dimensions[col[0].column_letter].width = min(max(len(str(c.value or "")) for c in col) + 4, 40)

print(f"Raw rows: {start_rows}")
print(f"Duplicates removed: {len(removed)}  {removed}")
print(f"Clean tickets saved to tickets_clean.xlsx: {len(df)}")
print(f"Channels:  {sorted(df['channel'].unique())}")
print(f"Districts: {sorted(df['district'].unique())}")
