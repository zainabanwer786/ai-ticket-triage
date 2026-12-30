"""
Runs the whole ticket pipeline with one command. The Excel button starts this file.
It does no work of its own: it only starts the five existing scripts in the right order.

Usage:  python run_pipeline.py
"""
import csv
import os
import shutil
import subprocess
import sys
from datetime import datetime

os.chdir(os.path.dirname(os.path.abspath(__file__)))

RESULT_FILES = ["zendesk_export_week38_FAKE.csv", "answer_key_FAKE.csv", "tickets_redacted.csv",
                "classified_tickets.csv", "accuracy_summary.txt", "mismatches_to_review.csv",
                "tickets_clean.xlsx"]


def stop(message):
    print(f"\nSTOPPED: {message}")
    sys.exit(1)


def run(title, *command):
    print(f"\n=== {title} ===", flush=True)
    if subprocess.run([sys.executable, *command]).returncode != 0:
        stop(f"{command[0]} did not finish. The message above says why.")


def count_unlabelled():
    with open("classified_tickets.csv", newline="", encoding="utf-8") as f:
        return sum(row["status"] != "OK" for row in csv.DictReader(f))


def load_api_key():
    """Excel does not see a key that was set only in the VS Code terminal, so also look in the Windows user settings."""
    if not os.environ.get("ANTHROPIC_API_KEY") and sys.platform == "win32":
        import winreg
        try:
            with winreg.OpenKey(winreg.HKEY_CURRENT_USER, "Environment") as k:
                os.environ["ANTHROPIC_API_KEY"] = winreg.QueryValueEx(k, "ANTHROPIC_API_KEY")[0]
        except FileNotFoundError:
            pass
    if not os.environ.get("ANTHROPIC_API_KEY"):
        stop("No API key found. Do the one-time API key step first.")


load_api_key()

# Keep the last run's results, so a new run never destroys them
old = [f for f in RESULT_FILES if os.path.exists(f)]
if old:
    backup = os.path.join("previous_runs", datetime.now().strftime("%Y-%m-%d_%H-%M-%S"))
    os.makedirs(backup)
    for f in old:
        shutil.copy2(f, backup)
    print(f"Last results saved in {backup}")

run("Step 1 of 5: generate tickets", "generate_fake_tickets.py")
run("Step 2 of 5: hide personal details", "redact_pii.py")

# New tickets reuse the same ticket numbers, so the old labels must go or they would be used again
if os.path.exists("classified_tickets.csv"):
    os.remove("classified_tickets.csv")
run("Step 3 of 5: Claude labels one test ticket", "classify_tickets.py", "--limit", "1")
if count_unlabelled():
    stop("Claude could not label the test ticket. Check your API key, credit and internet.")
run("Step 3 of 5: Claude labels the rest (this takes a few minutes)", "classify_tickets.py")
if count_unlabelled():
    run("Step 3 of 5: retry the tickets that failed", "classify_tickets.py")
if count_unlabelled():
    stop("Some tickets still have no label. Please try again later.")

run("Step 4 of 5: check accuracy", "check_accuracy.py")
run("Step 5 of 5: clean the data for Excel", "clean_tickets.py")
print("\nALL DONE. Excel will now update the dashboard.")
