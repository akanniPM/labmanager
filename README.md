# 🔧 FixFlow — Repair Hub Management Dashboard

A full-stack Flask web application for managing Nigerian phone/device repair hubs. Track repairs through a visual pipeline, manage technicians, monitor inventory stock levels, and serve a REST API for integration with automation tools like n8n and WhatsApp bots.

## 🛠️ Tech Stack

- **Backend:** Python 3, Flask, Flask-SQLAlchemy, Flask-Migrate
- **Database:** SQLite (dev) / PostgreSQL (production-ready)
- **Frontend:** Jinja2 Templates, Vanilla CSS, Vanilla JavaScript
- **Design:** Dark mode, glassmorphism, gradient accents, responsive

## ✨ Features

- **Dashboard** — KPI cards with animated counters, repair pipeline visualization, technician workload
- **Repairs Management** — Full CRUD with status pipeline (Intake → Assigned → Repairing → QA → Ready → Collected)
- **Technician Management** — Add, activate/deactivate, track workload
- **Inventory Tracking** — Stock levels with visual bars, low-stock alerts, restock functionality
- **Parts Allocation** — Allocate parts from inventory to repairs, auto-deduct stock
- **REST API** — JSON endpoints for external integrations (`/api/repairs`, `/api/stats`, `/api/inventory`)
- **Nigerian Localization** — Naira (₦) currency, Nigerian phone formats, local repair hub terminology

## 🚀 Quick Start

```bash
# 1. Navigate to the project
cd fixflow

# 2. Create a virtual environment
python -m venv venv
venv\Scripts\activate   # Windows
# source venv/bin/activate  # macOS/Linux

# 3. Install dependencies
pip install -r requirements.txt

# 4. Run the app (auto-seeds demo data)
python run.py
```

Open **http://127.0.0.1:5000** in your browser.

## 📁 Project Structure

```
fixflow/
├── run.py                    # Entry point
├── config.py                 # Configuration (SQLite / PostgreSQL)
├── requirements.txt          # Dependencies
├── app/
│   ├── __init__.py           # App factory
│   ├── models.py             # SQLAlchemy models
│   ├── seed.py               # Demo data seeder
│   ├── routes/
│   │   ├── dashboard.py      # Dashboard with KPIs
│   │   ├── repairs.py        # Repairs CRUD
│   │   ├── technicians.py    # Technician management
│   │   ├── inventory.py      # Inventory & stock
│   │   └── api.py            # REST API endpoints
│   ├── templates/            # Jinja2 HTML templates
│   └── static/               # CSS & JavaScript
```

## 🔗 API Endpoints

| Endpoint | Method | Description |
|---|---|---|
| `/api/stats` | GET | Dashboard KPIs (revenue, active repairs, etc.) |
| `/api/repairs` | GET | All repairs as JSON |
| `/api/inventory` | GET | Full inventory catalog |
| `/api/inventory/low-stock` | GET | Parts below threshold |
| `/api/technicians` | GET | All technicians with job counts |

## 🔄 Switching to PostgreSQL

Set the `DATABASE_URL` environment variable:

```bash
set DATABASE_URL=postgresql://user:password@localhost:5432/fixflow
```

## 📄 License

MIT License — Built by Taiwo Adejumo
