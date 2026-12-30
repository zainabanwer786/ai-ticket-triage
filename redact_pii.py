"""
Step 2 - Hide personal information (PII) BEFORE any ticket is sent to an AI model.

Reads the raw ticket export and writes a copy where student/parent names, phone
numbers, emails and street addresses are replaced with placeholders like [PHONE].
Runs 100% locally - nothing leaves your computer.

Usage:  python redact_pii.py zendesk_export_week38_FAKE.csv
Output: tickets_redacted.csv
"""
import csv
import re
import sys

# Common first names - used to spot "Firstname Lastname" in free text.
# (Rule-based approach for this demo. In production you'd use a dedicated PII tool,
#  e.g. Microsoft Presidio, plus the names already stored in the student system.)
COMMON_FIRST_NAMES = {
    "emma", "liam", "olivia", "noah", "ava", "ethan", "sophia", "mason", "mia", "lucas",
    "amelia", "logan", "harper", "aiden", "ella", "jack", "zoe", "caleb", "lily", "owen",
    "james", "william", "benjamin", "elijah", "henry", "alexander", "michael", "daniel",
    "matthew", "joseph", "david", "samuel", "john", "ryan", "nathan", "isaac", "dylan",
    "charlotte", "isabella", "evelyn", "abigail", "emily", "elizabeth", "sofia", "avery",
    "scarlett", "grace", "chloe", "victoria", "riley", "aria", "nora", "hannah", "layla",
    "sarah", "jessica", "jennifer", "ashley", "maria", "laura", "rachel", "megan", "anna",
}

PATTERNS = [
    ("EMAIL",   re.compile(r"\b[\w.+-]+@[\w-]+(\.[\w-]+)+\b")),
    ("PHONE",   re.compile(r"\b(\+?1[\s.-]?)?\(?\d{3}\)?[\s.-]?\d{3}[\s.-]?\d{4}\b")),
    ("ADDRESS", re.compile(r"\b\d{1,5}\s+(?:[A-Z][a-z]+\s+){1,3}"
                           r"(?:St|Street|Ave|Avenue|Rd|Road|Dr|Drive|Ln|Lane|Ct|Court|Blvd|Way|Cir|Circle)\b\.?")),
]
# "Firstname Lastname" where Firstname is in the common-names list (e.g. "Emma Johnson")
NAME = re.compile(r"\b(?:" + "|".join(n.capitalize() for n in sorted(COMMON_FIRST_NAMES)) +
                  r")\s+[A-Z][a-z]+(?:-[A-Z][a-z]+)?\b")


def redact(text, known_names=()):
    """Return (redacted_text, set_of_pii_types_found)."""
    found = set()
    # 1) Names we already know from the ticket fields (e.g. the requester)
    for n in known_names:
        if n and n in text:
            text = text.replace(n, "[NAME]")
            found.add("NAME")
    # 2) Structured PII: emails, phones, addresses
    for label, pat in PATTERNS:
        text, n = pat.subn(f"[{label}]", text)
        if n:
            found.add(label)
    # 3) Other names in free text: "Firstname Lastname" where first name is a common name
    text, n = NAME.subn("[NAME]", text)
    if n:
        found.add("NAME")
    return text, found


def main(path):
    with open(path, newline="", encoding="utf-8") as f:
        rows = list(csv.DictReader(f))

    out = []
    for r in rows:
        known = [r.get("Requester", "").strip()]
        subj, f1 = redact(r["Subject"].strip(), known)
        desc, f2 = redact(r["Description"], known)
        types = sorted(f1 | f2)
        out.append({
            "Ticket ID": r["Ticket ID"],
            "Subject_redacted": subj,
            "Description_redacted": desc,
            "pii_found": "Yes" if types else "No",
            "pii_types": ", ".join(types),
        })

    with open("tickets_redacted.csv", "w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=list(out[0]))
        w.writeheader()
        w.writerows(out)

    n_pii = sum(o["pii_found"] == "Yes" for o in out)
    print(f"Redacted {len(out)} tickets -> tickets_redacted.csv ({n_pii} contained personal info)")


if __name__ == "__main__":
    main(sys.argv[1] if len(sys.argv) > 1 else "zendesk_export_week38_FAKE.csv")
