"""
Step 3 - Classify each (already redacted) support ticket with Claude.

Reads:   tickets_redacted.csv   (made by redact_pii.py - no personal info inside)
Writes:  classified_tickets.csv (one row per ticket with Claude's labels)

Usage:
  python classify_tickets.py --limit 5     # test run on 5 tickets first
  python classify_tickets.py               # run on all tickets

If it stops halfway (internet drop, etc.), just run it again:
tickets already classified are skipped, so you never pay twice.

Needs:  pip install anthropic
        and your API key set in the terminal (see instructions).
"""
import argparse
import csv
import json
import os
import sys
import time

MODEL = "claude-haiku-5-5"   # small, fast, cheap model - plenty for classification

CATEGORIES = [
    "Late or missed bus", "Route or stop change", "Parent app or portal login",
    "GPS or tracking issue", "Student assignment", "Driver tablet or inspections",
    "Field trip", "Reports or data export", "Billing or contract", "Other or general question",
]
URGENCIES = ["High", "Medium", "Low"]
SENTIMENTS = ["Angry", "Frustrated", "Worried", "Neutral", "Positive"]
TEAMS = ["Dispatch Support", "Routing Support", "Parent App Support",
         "GPS & Hardware", "Account Management", "General Support"]

# The triage policy - written like a real support team's rules.
SYSTEM_PROMPT = f"""You are a support-ticket triage assistant for a school bus routing software company.
Customers are school districts (transportation directors, route planners, dispatchers, school staff) and parents.
Personal details in tickets have been replaced with placeholders like [NAME], [PHONE], [ADDRESS], [EMAIL].

Classify the ticket. Choose EXACTLY one value from each list.

category: {CATEGORIES}
urgency rules:
  - High: a child's safety or whereabouts is at risk (missed/wrong stop, child missing, unsafe stop),
    a privacy breach (seeing another family's child data), or a system failure stopping live operations
    (GPS/map down, driver can't log in before a route).
  - Medium: blocks someone's work or recurs, but no immediate safety risk (route changes, sync issues,
    recurring lateness, new student assignment, deadlines within days).
  - Low: how-to questions, billing, reports, feedback, single login problems.
sentiment: {SENTIMENTS}
team: {TEAMS}
  - Dispatch Support: live-day bus problems (late/missed bus, missing child, delay alerts)
  - Routing Support: routes, stops, student assignment
  - Parent App Support: parent app/portal access
  - GPS & Hardware: GPS, live map, driver tablets
  - Account Management: invoices, contracts, pricing
  - General Support: everything else (reports, field trips, training, how-to)

Reply with ONLY a JSON object, no other text:
{{"category": "...", "urgency": "...", "sentiment": "...", "team": "...", "reason": "max 15 words"}}"""

ALLOWED = {"category": CATEGORIES, "urgency": URGENCIES, "sentiment": SENTIMENTS, "team": TEAMS}
OUT_FIELDS = ["Ticket ID", "ai_category", "ai_urgency", "ai_sentiment", "ai_team", "ai_reason", "status"]


def parse_and_check(text):
    """Turn Claude's reply into a dict and make sure every value is from the allowed lists."""
    text = text.strip()
    start, end = text.find("{"), text.rfind("}")   # tolerate stray text around the JSON
    data = json.loads(text[start:end + 1])
    for field, allowed in ALLOWED.items():
        if data.get(field) not in allowed:
            raise ValueError(f"invalid {field}: {data.get(field)!r}")
    return data


def classify(client, subject, description, retries=2):
    """Send one ticket to Claude. Retry if the answer is not valid. Returns (data, status)."""
    ticket = f"Subject: {subject}\nDescription: {description}"
    last_error = ""
    for attempt in range(retries + 1):
        try:
            msg = client.messages.create(
                model=MODEL,
                max_tokens=1024,       # room in case the model "thinks" before answering
                system=SYSTEM_PROMPT,
                messages=[{"role": "user", "content": ticket}],
            )
            # The reply can contain a "thinking" block before the answer - use only the text block(s)
            text = "".join(b.text for b in msg.content if getattr(b, "type", "") == "text")
            return parse_and_check(text), "OK"
        except Exception as e:      # bad JSON, invalid label, or a temporary API error
            last_error = str(e)[:80]
            time.sleep(2 * (attempt + 1))
    return {}, f"ERROR: {last_error}"


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--input", default="tickets_redacted.csv")
    ap.add_argument("--output", default="classified_tickets.csv")
    ap.add_argument("--limit", type=int, default=None, help="only classify this many (for testing)")
    args = ap.parse_args()

    if not os.environ.get("ANTHROPIC_API_KEY"):
        sys.exit("No API key found. In the terminal run:  $env:ANTHROPIC_API_KEY=\"your-key-here\"")

    import anthropic
    client = anthropic.Anthropic()

    with open(args.input, newline="", encoding="utf-8") as f:
        tickets = list(csv.DictReader(f))

    # Resume: skip tickets already classified successfully in an earlier run
    done = {}
    if os.path.exists(args.output):
        with open(args.output, newline="", encoding="utf-8") as f:
            done = {r["Ticket ID"]: r for r in csv.DictReader(f) if r["status"] == "OK"}

    todo = [t for t in tickets if t["Ticket ID"] not in done]
    if args.limit:
        todo = todo[:args.limit]
    print(f"{len(done)} already done, classifying {len(todo)} now with {MODEL}...")

    results = dict(done)
    for i, t in enumerate(todo, 1):
        data, status = classify(client, t["Subject_redacted"], t["Description_redacted"])
        results[t["Ticket ID"]] = {
            "Ticket ID": t["Ticket ID"],
            "ai_category": data.get("category", ""), "ai_urgency": data.get("urgency", ""),
            "ai_sentiment": data.get("sentiment", ""), "ai_team": data.get("team", ""),
            "ai_reason": data.get("reason", ""), "status": status,
        }
        print(f"  [{i}/{len(todo)}] #{t['Ticket ID']}: {data.get('category', status)} / {data.get('urgency', '')}")

        # save after every 10 tickets (and at the end) so nothing is lost if it stops
        if i % 10 == 0 or i == len(todo):
            order = [t["Ticket ID"] for t in tickets if t["Ticket ID"] in results]
            with open(args.output, "w", newline="", encoding="utf-8") as f:
                w = csv.DictWriter(f, fieldnames=OUT_FIELDS)
                w.writeheader()
                w.writerows(results[k] for k in order)

    errors = sum(r["status"] != "OK" for r in results.values())
    print(f"\nSaved {len(results)} tickets to {args.output}  ({errors} errors)")
    if errors:
        print("Run the same command again to retry the errors.")


if __name__ == "__main__":
    main()
