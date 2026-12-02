# 🛡️ CyberLog — Cybersecurity Log Correlation & Incident Triage Platform

A Python-based platform that ingests authentication, firewall and application logs, normalizes them, detects suspicious attack patterns, scores incidents by risk, and presents everything in an interactive analyst dashboard.

---

## 🚀 Quick Start

```bash
# Install dependencies
pip install -r requirements.txt

# Run the dashboard
python -m streamlit run dashboard/app.py
```

Open **http://localhost:8501** in your browser.

---

## 🔍 What It Does

| Stage | Description |
|---|---|
| **Ingest** | Reads CSV/JSON logs from 3 sources |
| **Normalize** | Unifies schema, parses timestamps to UTC |
| **Quality Check** | Detects duplicates, bad timestamps, missing fields |
| **Correlate** | Finds attack patterns within configurable time windows |
| **Score** | Assigns explainable 0–100 risk score to each incident |
| **Dashboard** | 7-page Streamlit UI for analyst review |

---

## 🧠 Correlation Rules

| Rule | Attack Pattern |
|---|---|
| Repeated Failed Logins | Brute force |
| Success After Failure Burst | Possible account compromise |
| Multi-Account From Single IP | Credential stuffing |
| Firewall Block + Auth Failures | Coordinated network attack |
| App Errors + Auth Events | Exploitation attempt |

---

## 📊 Dashboard Pages

- **Overview** — KPIs, charts, recent incidents
- **Log Explorer** — Searchable, filterable events table + CSV export
- **Data Quality** — Rejection rates, gauge chart, drill-down
- **Incident Correlation** — Filtered incidents with detail cards
- **Event Timeline** — Scatter plot + density heatmap
- **Correlation Rules** — Rule definitions, scores, hit stats
- **Analyst Review** — Status workflow + notes per incident

---

## ⚙️ Configuration

Copy `.env.example` to `.env` and adjust:

```
MONGODB_URI=mongodb://localhost:27017
MONGODB_DB=cyberlog
CORRELATION_WINDOW_MINUTES=5
FAILED_LOGIN_THRESHOLD=3
MULTI_ACCOUNT_THRESHOLD=3
```

> If MongoDB is unavailable, the system automatically falls back to local JSON files.

---

## 🗂️ Project Structure

```
cyberlog/
├── ingestion/        # Log loading
├── normalization/    # Schema unification + merging
├── data_quality/     # Quality checks
├── correlation/      # Attack pattern detection
├── scoring/          # Risk scoring
├── database/         # MongoDB / CSV fallback storage
├── datasets/         # Synthetic data generator
├── dashboard/        # Streamlit UI (7 pages)
├── pipeline.py       # Orchestrator
└── config.py         # Central configuration
```

---

## 🛠️ Tech Stack

`Python 3.11` · `Streamlit` · `Pandas` · `Plotly` · `MongoDB` · `python-dotenv` · `Faker`

---

> ⚠️ **Disclaimer:** Alerts are investigation leads only. They do not confirm malicious activity.
