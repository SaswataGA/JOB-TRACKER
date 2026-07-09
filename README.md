# 📋 Job Application Tracker

A command-line tool for tracking job/internship applications through a full
pipeline — from Wishlist to Offer — with an audit-trail-based analytics
engine that computes real conversion rates and average time between stages.
Built to actually use during a real internship search, not just as a demo.

---

## 📋 Table of Contents

- [Features](#-features)
- [Demo](#-demo)
- [Folder Structure](#-folder-structure)
- [Technologies](#-technologies)
- [Installation](#-installation)
- [Usage](#-usage)
- [How the Analytics Work](#-how-the-analytics-work)
- [Running Tests](#-running-tests)
- [Configuration](#-configuration)
- [Troubleshooting / FAQ](#-troubleshooting--faq)
- [Future Work](#-future-work)
- [License](#-license)
- [Author](#-author)

---

## ✨ Features

- ✅ Track applications through 8 pipeline stages (Wishlist → Applied → OA →
  Phone Screen → Interview → Offer/Rejected/Withdrawn) — flexible, not a
  rigid state machine, because real hiring processes skip steps
- ✅ Full **audit trail**: every status change is logged with a date, not just
  overwritten
- ✅ **Funnel analytics**: conversion rates between any two stages (e.g.
  "Applied → Interview: 34%") and average days between stages, computed from
  real historical data
- ✅ **Follow-up reminders**: flags applications that need a nudge, and
  automatically stops reminding once an application reaches a final outcome
- ✅ Search by company or role
- ✅ Full detail + history view per application
- ✅ CSV export for backup/spreadsheet analysis
- ✅ 49 unit tests, including hand-verified analytics math

---

## 🖥 Demo

```
==================================
   Job Application Tracker
==================================
1. Add New Application
2. View All Applications
3. Update Application Status
4. View Application Details & History
5. Search Applications
6. Follow-Up Reminders
7. Funnel Analytics
8. Delete Application
9. Export to CSV
10. Exit
==================================

Choose an option: 7

-- Current Pipeline (by current status) --
  Wishlist       0
  Applied        3
  OA             1
  Interview      2
  Offer          1
  Rejected       2

-- Key Conversion Rates --
  Applied → Interview: 33.3%
  Interview → Offer: 50.0%
  Applied → Offer: 11.1%

-- Average Time Between Stages --
  Applied → Interview: 6.5 days
  Interview → Offer: 9.0 days
```

---

## 📁 Folder Structure

```
job-tracker/
├── src/
│   ├── __init__.py
│   ├── main.py              # CLI entry point
│   ├── models.py             # Application & StatusHistoryEntry, pipeline stages
│   ├── database.py           # SQLite storage: applications + status_history
│   ├── analytics.py          # Pure functions: conversion rates, transition timing
│   ├── csv_export.py         # Backup/export logic
│   ├── validators.py         # Input validation
│   ├── config.py             # Config loader
│   └── logger_setup.py       # Logging configuration
├── tests/
│   ├── __init__.py
│   ├── test_models.py
│   ├── test_database.py
│   ├── test_analytics.py         # Hand-verified conversion/timing math
│   └── test_validators.py
├── config/
│   └── settings.json
├── data/                      # SQLite DB created here at runtime (gitignored)
├── logs/                      # App logs (gitignored)
├── requirements.txt
├── .gitignore
├── LICENSE
└── README.md
```

---

## 🛠 Technologies

- **Python 3.11+**
- **SQLite3** (built-in `sqlite3`)
- **statistics** module (for averaging transition days)
- **unittest** for testing
- Standard library only — no external dependencies to run the app

---

## ⚙️ Installation

```bash
git clone https://github.com/<your-username>/job-tracker.git
cd job-tracker

python3 -m venv venv
source venv/bin/activate      # Windows: venv\Scripts\activate

pip install -r requirements.txt   # optional - only needed for coverage tool
```

---

## ▶️ Usage

```bash
python3 -m src.main
```

Add your first application (option 1), then update its status as things
progress (option 3) — every update is timestamped automatically so the
analytics stay accurate without any extra effort from you.

---

## 🧮 How the Analytics Work

Every status change is appended to a `status_history` table (never
overwritten), so the app can reconstruct, for any application, exactly
when it reached each stage.

**Conversion rate** (`Applied → Interview: 33%`) = the percentage of
applications that *ever* reached "Applied" which *also* reached "Interview" —
computed from the earliest date each stage was reached per application.

**Average transition time** (`Applied → Interview: 6.5 days`) = the mean
number of days between reaching the two stages, averaged only across
applications that reached both.

Both distinguish "no data yet" (shown as `N/A`) from "0% conversion" (a real
computed rate) — they're not the same thing, and conflating them would be
misleading. See `tests/test_analytics.py` for worked examples with exact
expected values, verified before the tests were written.

---

## 🧪 Running Tests

```bash
python3 -m unittest discover -s tests -v
```

Expected: **49 tests, all passing.**

---

## 🔧 Configuration

Edit `config/settings.json`:

```json
{
    "database_path": "data/jobs.db",
    "log_file": "logs/app.log",
    "default_follow_up_days": 7
}
```

---

## ❓ Troubleshooting / FAQ

**Q: `ModuleNotFoundError: No module named 'src'`**
A: Run with `python3 -m src.main` from the project root, not `python3 src/main.py`.

**Q: I accidentally moved an application to the wrong stage.**
A: Just update it again to the correct stage — the history keeps every
change, so nothing is lost, and the incorrect intermediate entry just
becomes part of the record (which is realistic anyway — sometimes status
information genuinely changes).

**Q: Why does "Interview → Offer" sometimes show 0.0% instead of N/A?**
A: 0.0% means applications *did* reach Interview, but none of them
(yet) reached Offer — that's a real, meaningful zero. `N/A` only appears
when *nobody* has ever reached the starting stage at all.

---

## 🚀 Future Work

- [ ] Email parsing integration to auto-detect rejection/interview emails
- [ ] Chrome extension to auto-fill applications from job postings
- [ ] Weekly digest/summary report
- [ ] Multiple follow-up reminders per application (not just one active at a time)
- [ ] Tags/labels (e.g. "dream company", "referral")

---

## 📄 License

MIT License — see [LICENSE](LICENSE).

---

## 👤 Author

**[Your Name]**
GitHub: [@your-username](https://github.com/your-username)
