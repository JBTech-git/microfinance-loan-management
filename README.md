# Jaynovix — Microfinance & Loan Management System

**Innovate • Build • Grow**

A multi-portal Django & Tailwind CSS microfinance loan management platform supporting **Headquarters (HQ)**, **Branch Operations**, and **Field Agents**, along with a public marketing website (`/`, `/services/`, `/blog/`).

---

## Tech Stack

- **Backend:** Python 3.12, Django 5.2.3, Django REST Framework 3.16.0
- **Database:** SQLite (`db.sqlite3` by default)
- **Frontend:** Django Templates, Tailwind CSS, Alpine.js, ApexCharts, FullCalendar, Flatpickr, Vite
- **PDF Generation:** Playwright (loan application, disbursement, and NOC PDFs)
- **Static Files:** WhiteNoise

---

## Architecture & Portals

| App / Module | URL Prefix | Purpose |
|---|---|---|
| `main` | `/`, `/services/`, `/blog/` | Public landing page with live EMI estimator, loan product catalog, slug-based financial blog, and project settings |
| `headquater` | `/hq/` | HQ admin portal, branch management, HQ RBAC (`HeadquarterEmployee` / `Role`), HQ wallets, fund transfers, Chart of Accounts, and final loan/NOC approvals |
| `branch` | `/branch/` | Branch operations portal, branch RBAC (`BranchEmployee` / `BranchRole` / `BranchPermission`), agent management, first-tier loan review, disbursements, EMI scheduling/rescheduling, and agent cash deposit reconciliation |
| `agent` | `/agent/` | Field agent portal (`Agent`) for customer KYC onboarding, loan drafts, document re-uploads, and EMI collection |
| `loan` | Shared domain | Core loan models (`LoanApplication`, `CustomerDetail`, `LoanPeriod`, `LoanEMISchedule`, `EmiCollectionDetail`, `DisbursementLog`, `LoanCloseRequest`, `ChartOfAccount`), rescheduling service, and PDF templates |

---

## Local Setup

1. **Clone & create virtual environment**
   ```bash
   python -m venv venv
   # Windows PowerShell:
   .\venv\Scripts\Activate.ps1
   # Linux/macOS:
   source venv/bin/activate
   ```

2. **Install Python dependencies**
   ```bash
   pip install -r requirements.txt
   ```

3. **Configure environment variables**
   Copy `.env.example` to `.env` and set required values:
   ```env
   DEBUG=True
   SECRET_KEY=your-secret-key
   ALLOWED_HOSTS=localhost,127.0.0.1
   ```

4. **Apply database migrations**
   ```bash
   python manage.py migrate
   ```

5. **Run the development server**
   ```bash
   python manage.py runserver
   ```
   - Public Site: `http://127.0.0.1:8000/`
   - Services Page: `http://127.0.0.1:8000/services/`
   - Financial Blog: `http://127.0.0.1:8000/blog/`
   - HQ Login: `http://127.0.0.1:8000/hq/login/`
   - Branch Login: `http://127.0.0.1:8000/branch/login/`
   - Agent Login: `http://127.0.0.1:8000/agent/login/`

---

## Useful Management Commands

- **Update overdue EMIs (nightly job):**
  ```bash
  python manage.py update_overdue_emis
  ```
- **Seed Chart of Accounts:**
  ```bash
  python manage.py seed_chart_of_accounts
  ```
- **Setup HQ / Branch roles & permissions:**
  ```bash
  python manage.py setup_roles
  python manage.py setup_branch_permissions
  ```

---

## Frontend Asset Bundling (Optional)

If modifying Tailwind/Vite source files:
```bash
npm install
npm run build
```
Global UI enhancements for the portals and login pages are located in `static/main/css/modern-ui.css`.

---

## Testing & Verification

Run Django system checks and security regression tests:
```bash
python manage.py check
python manage.py test loan
```
