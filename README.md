# CareDesk – Hospital Management Demo

A separate, beginner-friendly Hospital Management application built with **Python + FastAPI**. It demonstrates how one application can call your existing Healthcare GenAI API.

> **Safety:** This is a learning/demo project. It uses synthetic sample records only. Do not enter real patient information, protected health information (PHI), or production credentials.

## What is included

- Responsive browser dashboard.
- Synthetic patient directory with search.
- Add patient form backed by SQLite.
- Dashboard count endpoint.
- Health endpoint.
- Server-side proxy to your Healthcare GenAI `POST /ask` endpoint.
- API key stays on the server; it is never sent to browser JavaScript.
- Dockerfile for optional container deployment.

## Architecture

```text
Browser
  |
  | same-origin requests
  v
Hospital Management FastAPI (this project)
  |-- SQLite patient records (synthetic demo data)
  |
  | POST /ask + x-api-key (server-to-server)
  v
Healthcare GenAI FastAPI on Render
  https://healthcare-genai-dev.onrender.com
```

These are two independent applications. This project does not deploy or modify your Healthcare GenAI project.

## Requirements

- Python 3.10 or newer (Python 3.12 recommended)
- Internet connection for the GenAI connection
- A valid, rotated Healthcare GenAI API key configured on the server

## Run locally – Ubuntu / WSL

Open a terminal in this folder:

```bash
cd "/mnt/c/Gen AI Projects/hospital-management-demo"
```

Create and activate a virtual environment:

```bash
python3 -m venv .venv
source .venv/bin/activate
```

Install dependencies:

```bash
python -m pip install --upgrade pip
pip install -r requirements.txt
```

Configure the GenAI API key for this terminal session:

```bash
export HEALTHCARE_GENAI_BASE_URL="https://healthcare-genai-dev.onrender.com"
export HEALTHCARE_GENAI_API_KEY="PASTE_YOUR_ROTATED_KEY_HERE"
```

Do not paste your key into chat, GitHub, README files, or screenshots. For a persistent local setup, use a private `.env` file and a dotenv loader; this starter intentionally avoids automatically loading `.env`.

Start the application:

```bash
uvicorn app.main:app --host 127.0.0.1 --port 8001 --reload
```

Open:

- Dashboard: http://127.0.0.1:8001
- Swagger API docs: http://127.0.0.1:8001/docs
- Health: http://127.0.0.1:8001/health

Stop the server with `Ctrl+C`.

## Test the local API

Health check:

```bash
curl http://127.0.0.1:8001/health
```

List synthetic patients:

```bash
curl http://127.0.0.1:8001/api/patients
```

Add a synthetic patient:

```bash
curl -X POST http://127.0.0.1:8001/api/patients \
  -H "Content-Type: application/json" \
  -d '{"full_name":"Ananya Rao","age":29,"gender":"Female","phone":"9000000099"}'
```

Dashboard summary:

```bash
curl http://127.0.0.1:8001/api/dashboard
```

## Test the Healthcare GenAI connection

1. Rotate the API key that was previously exposed.
2. Confirm the new key is configured in the Healthcare GenAI Render service using the exact environment-variable name expected by that app.
3. Set `HEALTHCARE_GENAI_API_KEY` in the environment where this Hospital Management app runs.
4. Open the dashboard and use the GenAI Assistant with a synthetic/general analytics question, for example: `What is the readmission rate?`

The browser calls this application's `POST /api/genai/ask`. This server then forwards the question to:

`POST https://healthcare-genai-dev.onrender.com/ask`

with the `x-api-key` header and JSON body:

```json
{"question":"What is the readmission rate?"}
```

The upstream response is returned to the dashboard.

### Important integration note

The proxy expects your Healthcare GenAI endpoint to accept:
- `POST /ask`
- Header: `x-api-key: <secret>`
- JSON body: `{"question":"..."}`

That matches the Swagger example you inspected. The response is displayed as returned, without assuming a particular response field.

## API endpoints in this application

| Method | Endpoint | Purpose |
|---|---|---|
| GET | `/` | Dashboard |
| GET | `/health` | Health check |
| GET | `/api/patients` | List/search synthetic patients |
| POST | `/api/patients` | Register a synthetic patient |
| GET | `/api/dashboard` | Dashboard counts |
| POST | `/api/genai/ask` | Server-side call to Healthcare GenAI |
| GET | `/docs` | Interactive API documentation |

## Environment variables

| Variable | Required | Purpose |
|---|---|---|
| `HEALTHCARE_GENAI_BASE_URL` | No | Defaults to your deployed GenAI base URL |
| `HEALTHCARE_GENAI_API_KEY` | For GenAI requests | Secret key sent to GenAI server |
| `HOSPITAL_DB_PATH` | No | SQLite file path; defaults to `hospital.db` |

## Docker (optional)

Build:

```bash
docker build -t hospital-management-demo .
```

Run:

```bash
docker run --rm -p 8001:8001 \
  -e HEALTHCARE_GENAI_API_KEY="YOUR_ROTATED_KEY" \
  hospital-management-demo
```

Then open http://127.0.0.1:8001.

Do not put a real API key in a Dockerfile or commit it to source control. For hosted deployment, use the hosting provider's secret/environment settings.

## Project structure

```text
hospital-management-demo/
├── app/
│   ├── __init__.py
│   └── main.py
├── static/
│   ├── index.html
│   ├── styles.css
│   └── app.js
├── tests/
├── .env.example
├── .gitignore
├── Dockerfile
├── README.md
└── requirements.txt
```

## Limitations

- This is a teaching prototype, not a production hospital information system.
- No login, roles, audit trail, encryption-at-rest policy, backups, or clinical workflow validation are implemented.
- The sample patient database is local SQLite and is not suitable for multi-user production deployment.
- Use synthetic data only.
