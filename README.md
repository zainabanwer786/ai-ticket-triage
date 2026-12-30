# AI ticket triage

One click in Excel sorts a week of customer support tickets with AI and updates a dashboard.

**Practice project using made-up tickets. Not made for or with BusPlanner.**

## The problem
Support teams read and sort every ticket by hand. Urgent ones can get lost, and it is hard to see where replies are slow.

## What it does
1. Creates a week of made-up school bus support tickets
2. Hides names, phone numbers, emails and addresses before anything goes to the AI
3. Asks Claude to label each ticket: topic, urgency, mood and team
4. Compares the labels with an answer key
5. Cleans the data and updates the Excel dashboard

## Test results
| | Week 1 | Week 2 |
|---|---|---|
| Urgent tickets found | 40 of 40 | 52 of 52 |
| Mood labelled correctly | 84% | 70.7% |

## Known limits
- Mood is the weakest label, and I am working on it next.
- Names are found with a list of common first names, so unusual names can be missed.
- Real tickets have no answer key, so a person would need to check a sample.

## Built with
Python, Claude API, Excel (VBA, pivot tables)

## How to run it
Needs Windows, Excel, Python and your own Claude API key.
1. Run: pip install anthropic pandas openpyxl
2. Save your key as an environment variable called ANTHROPIC_API_KEY
3. Open BusPlanner_Dashboard.xlsm and click "Run weekly report"
