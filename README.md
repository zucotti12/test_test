# AutoFlow — RPA SaaS for SME Finance Automation

**Tagline:** *Your finance team, on autopilot.*

AutoFlow is a vertical SaaS platform that automates the most painful and repetitive
finance/accounting tasks for small and medium businesses (SMEs): invoice capture &
posting, bank reconciliation, payment reminders, supplier onboarding, expense
reports. Bots combine **OCR + LLM (Claude) + RPA (Playwright)** to read documents,
understand them, and act inside the client's ERP / accounting tool / bank portal.

---

## 1. Business model

### 1.1 Target customer
- **Primary:** French / European SMEs, 10–250 employees, €2M–€50M revenue.
- **Pain:** 1–3 FTEs doing manual accounting data-entry, chasing payments, and
  toggling between 5 tools. Typical cost: €35k–€120k/year per FTE.
- **Buyer persona:** CFO, Head of Finance, or external accounting firm.

### 1.2 Pricing (land & expand)

| Plan         | Price / month | Bots included     | Volume cap               | Target                       |
|--------------|---------------|-------------------|--------------------------|------------------------------|
| Starter      | €199          | 2 bots            | 200 docs/mo              | Micro-firms, trial           |
| Growth       | €599          | 5 bots            | 1,500 docs/mo            | Core SME                     |
| Scale        | €1,499        | Unlimited bots    | 10,000 docs/mo           | Accounting firms, mid-market |
| Enterprise   | Custom        | Custom + on-prem  | Unlimited                | >250 employees               |

**Add-ons:** custom bot build (€2–8k one-shot), priority support (€299/mo), white-label
(€999/mo for accounting firms reselling to their clients).

### 1.3 Unit economics (target)
- Gross margin: **85%** (infra + Claude API ~ €15/client/mo at Growth tier).
- CAC payback: **<4 months** via outbound + partnerships with accounting firms.
- Net revenue retention: **>115%** via add-ons and bot expansion.
- Rule-of-40 target from year 2.

### 1.4 Go-to-market
1. **Phase 1 (month 0–3):** hand-delivered onboarding of 10 design-partner SMEs,
   flat €99/mo in exchange for feedback + case studies.
2. **Phase 2 (month 3–9):** outbound to accounting firms (they resell to their
   client book — each firm = 20–200 SME accounts unlocked).
3. **Phase 3 (month 9+):** self-serve signup + product-led growth on a free
   "invoice-OCR-only" tier capped at 50 docs/mo.

---

## 2. Product scope

### 2.1 Flagship bots (v1)

| Bot                          | What it does                                                                 | Saves/client   |
|------------------------------|------------------------------------------------------------------------------|----------------|
| `invoice_ingest`             | Watches an inbox / Drive, OCRs invoices, extracts structured data, posts to ERP | 15–30 h/mo  |
| `bank_reconciliation`        | Matches bank transactions to invoices / expense reports                      | 8–20 h/mo      |
| `payment_reminder`           | Tracks overdue invoices, sends personalised dunning emails in sequence        | 5–15 h/mo      |
| `supplier_onboarding`        | Collects IBAN/KYB docs, verifies them, creates vendor in ERP                 | 3–8 h/mo       |
| `expense_report`             | Parses receipts from mobile photos, categorises, routes for approval         | 4–10 h/mo      |

### 2.2 Integrations (v1)
- **ERP / accounting:** Pennylane, Sage, Cegid, QuickBooks, Xero.
- **Inbox:** Gmail, Outlook/Microsoft 365, IMAP.
- **Storage:** Google Drive, Dropbox, SharePoint.
- **Banking:** aggregators (Bridge, Powens) + direct CSV import.
- **Identity:** SSO via Google / Microsoft.

---

## 3. Technical architecture

```
                          ┌──────────────┐
                          │   Frontend   │  HTMX + Tailwind
                          │  (dashboard) │
                          └──────┬───────┘
                                 │  HTTPS
                          ┌──────▼───────┐
                          │   FastAPI    │  auth, REST, webhooks
                          │   backend    │
                          └──┬────────┬──┘
              schedules /    │        │    enqueue
              webhooks       │        │
                             ▼        ▼
                       ┌──────────┐  ┌──────────────┐
                       │ Postgres │  │ Redis broker │
                       └──────────┘  └──────┬───────┘
                                            │
                                  ┌─────────▼────────┐
                                  │  Celery workers  │
                                  │  (Bot runtime)   │
                                  └─────────┬────────┘
                                            │
                    ┌──────────────┬────────┼───────────┬──────────────┐
                    ▼              ▼        ▼           ▼              ▼
              Playwright      Claude API  Tesseract  IMAP/Gmail   ERP APIs
              (web RPA)       (LLM parse) (OCR fb)   (inbox)      (post entries)
```

**Stack:**
- Backend: Python 3.11, FastAPI, SQLAlchemy 2, Alembic, Pydantic v2
- Workers: Celery + Redis
- RPA: Playwright (browser automation), httpx (APIs)
- AI: Claude API (claude-sonnet-4-6 for doc understanding)
- OCR fallback: Tesseract via pytesseract
- DB: Postgres 15
- Frontend: Jinja2 + HTMX + Tailwind (low JS, fast iteration)
- Infra: Docker Compose (dev) → Kubernetes (prod), OVH / Scaleway EU for data residency

---

## 4. Repo layout

```
backend/
  app/
    api/           # FastAPI routers
    bots/          # bot implementations (one module per bot)
    core/          # config, security, logging
    db/            # SQLAlchemy session, Alembic env
    models/        # ORM models
    schemas/       # Pydantic schemas
    workers/       # Celery app + task registry
frontend/
  templates/       # Jinja2 HTMX templates
  static/          # Tailwind CSS, icons
docker/            # Dockerfiles, compose
docs/              # architecture, runbooks
tests/             # pytest
```

---

## 5. Getting started (dev)

```bash
cp .env.example .env                # set ANTHROPIC_API_KEY
docker compose -f docker/docker-compose.yml up --build
# backend:   http://localhost:8000
# dashboard: http://localhost:8000/app
```

---

## 6. Roadmap

- **M1** — Backend + flagship `invoice_ingest` bot + dashboard (this repo today).
- **M2** — 4 remaining bots, Stripe billing, accounting-firm multi-tenant mode.
- **M3** — Self-serve signup, free tier, landing funnel, SOC2 Type 1 prep.
- **M6** — Marketplace of 3rd-party bots (30% rev-share), French→EU expansion.

---

## 7. Why this wins

1. **Vertical focus** beats horizontal RPA (UiPath, Blue Prism are too generic/expensive for SMEs).
2. **AI-native**: Claude parses messy docs that deterministic RPA can't handle — 10x accuracy on real-world invoices.
3. **Accounting-firm wedge**: one partnership = 50+ clients, instant scale.
4. **Measurable ROI**: clients see €ssaved dashboard → low churn, easy upsell.
