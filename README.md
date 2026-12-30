# Securly Flex — Playwright & `pytest` Automation Framework

![Python](https://img.shields.io/badge/Python-3.12%2B-3776AB?logo=python&logoColor=white)
![Playwright](https://img.shields.io/badge/Playwright-Chromium%20%7C%20Firefox%20%7C%20WebKit-2EAD33?logo=playwright&logoColor=white)
![Pytest](https://img.shields.io/badge/Pytest-xdist%20Parallel-0A9EDC?logo=pytest&logoColor=white)
![Allure](https://img.shields.io/badge/Allure-Single--File%20Dashboard-FF4B4B)
![CI/CD](https://img.shields.io/badge/GitHub%20Actions-Quality%20Gate-2088FF?logo=githubactions&logoColor=white)

> Production-grade, environment-agnostic **Python + `pytest` + Playwright** automation framework for **Securly Flex** ([Live Testbed](https://web-ten-psi-j8u5vy6kqh.vercel.app)), engineered with multi-role `BrowserContext` isolation, `pytest-xdist` parallel execution, API contract & concurrency testing, and Allure + `pytest-html` reporting.

---

## Architecture Overview

```mermaid
flowchart LR
    CLI["pytest CLI (--env, --browser, -n auto, -m)"] --> Config["src/config/settings.py + data/*.json"]
    CLI --> Conftest["conftest.py (Role Contexts, StorageState, xdist Tenant Isolation)"]
    Conftest --> Pages["src/pages/ (Page Object Model)"]
    Conftest --> Client["src/utils/flex_client.py (httpx + Prod Safety Lock)"]
    Pages --> Tests["tests/ (auth, scheduling, autoassign, attendance, sis, e2e)"]
    Client --> Tests
    Tests --> Reports["artifacts/ (report.html, Allure Dashboard, Traces .zip, Video .webm)"]
```

---

## Project Structure

```text
securly-flex-playwright-sdet/
├── .github/workflows/
│   └── flex-quality-gate.yml     # CI Quality Gate (parallel pytest + Allure + HTML artifacts)
├── conftest.py                   # Multi-role BrowserContext, storageState, trace/video/screenshot hooks
├── pytest.ini                    # Markers (smoke, regression, api, ui, concurrency, readonly)
├── requirements.txt              # playwright, pytest, pytest-xdist, pytest-rerunfailures, allure-pytest, httpx
├── data/                         # Environment datasets (local.json, qa.json, staging.json, prod.json)
├── src/
│   ├── config/settings.py        # --env & --base-url configuration
│   ├── pages/                    # Page Object Model (BaseFlexPage, Login, Admin, Teacher, Student)
│   └── utils/                    # REST helper (flex_client.py) & test-data factories
└── tests/                        # Domain-organized test suites (scales to 1,000+ tests)
    ├── auth/                     # Login datasets, Skip Demo, StorageState, RBAC & tenant isolation
    ├── scheduling/               # Activity CRUD/contracts, priority rules, calendar navigation
    ├── autoassign/               # Autoassign engine, shared Room Cap, Contact Control, race conditions
    ├── attendance/               # Teacher attendance, Cut List sync, fault resilience
    ├── sis/                      # SIS CSV import/upload, Student Search, QR Check-In
    └── e2e/                      # Full school-day cross-role journeys
```

---

## Key Engineering Highlights

<table>
  <tr>
    <td width="50%" valign="top">
      <strong>🔐 Multi-Role Isolation &amp; <code>storageState</code></strong><br/>
      Session-cached <code>admin_page</code>, <code>teacher_page</code>, <code>student_page</code>, and <code>mobile_student_page</code> fixtures skip repetitive UI logins while keeping <code>pytest-xdist</code> workers isolated via <code>x-tenant-id</code>.
    </td>
    <td width="50%" valign="top">
      <strong>🌍 Environment-Agnostic + Prod Safety Lock</strong><br/>
      Target <code>local</code>, <code>qa</code>, <code>staging</code>, or <code>prod</code> via <code>--env</code> / <code>--base-url</code>. Destructive mutations are automatically blocked when targeting production.
    </td>
  </tr>
  <tr>
    <td width="50%" valign="top">
      <strong>🕵️ Failure Forensics (Playwright TS Parity)</strong><br/>
      • Inline failure screenshots embedded in <code>artifacts/report.html</code><br/>
      • <code>retain-on-failure</code> Traces (<code>.zip</code>) &amp; Videos (<code>.webm</code>) attached to Allure<br/>
      • Cross-browser (<code>--browser=chromium|firefox|webkit</code>) &amp; CI retries (<code>--reruns 2</code>)
    </td>
    <td width="50%" valign="top">
      <strong>🚦 2-Tier CI/CD Quality Gate</strong><br/>
      Fast Chromium gate on every push/PR, plus a nightly (<code>cron</code>) &amp; on-demand cross-browser matrix (<code>chromium</code>, <code>firefox</code>, <code>webkit</code>) publishing single-file Allure &amp; <code>pytest-html</code> artifacts.
    </td>
  </tr>
</table>

---

## Quick Start

```bash
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
playwright install chromium

# Run full parallel suite against local app (http://localhost:3000)
pytest -n auto --browser=chromium --html=artifacts/report.html --self-contained-html --alluredir=artifacts/allure-results

# Run production-safe read-only smoke checks against live Vercel deployment
pytest --env=prod -m "smoke and readonly" --html=artifacts/report.html --self-contained-html
```

---

## Running Test Groups (`pytest -m`)

| Group | Command | What It Covers |
| :--- | :--- | :--- |
| **Smoke** | `pytest -m smoke` | Fast critical-path checks (`/api/health`, Skip Login Demo, Teacher Schedule) |
| **Regression** | `pytest -n auto -m regression` | Full business-rule, priority, conflict, attendance, and E2E suite |
| **API & Contracts** | `pytest -n auto -m api` | REST contract, RBAC, scheduling rules, and concurrency tests |
| **UI / E2E** | `pytest -n auto -m ui` | Desktop & Mobile Playwright browser workflows |
| **Concurrency** | `pytest -m concurrency` | Parallel last-seat race-condition verification |
| **Prod Safe** | `pytest --env=prod -m "smoke and readonly"` | Strictly read-only checks safe for production |

---

## Viewing Reports

- **HTML Report:** Open `artifacts/report.html` directly in any browser (screenshots embedded inline).
- **Allure Dashboard:**
  ```bash
  npx --yes allure-commandline generate artifacts/allure-results -o artifacts/allure-report --clean --single-file
  ```
  Open `artifacts/allure-report/index.html` directly in any browser.
