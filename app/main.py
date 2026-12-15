import os
import sqlite3
from contextlib import contextmanager
from pathlib import Path
from typing import Optional

import httpx
from fastapi import FastAPI, HTTPException, Query
from fastapi.responses import FileResponse
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel, Field

ROOT = Path(__file__).resolve().parent.parent
DB_PATH = Path(os.getenv("HOSPITAL_DB_PATH", str(ROOT / "hospital.db")))
GENAI_BASE_URL = os.getenv(
    "HEALTHCARE_GENAI_BASE_URL",
    "https://healthcare-genai-dev.onrender.com"
).rstrip("/")
GENAI_API_KEY = os.getenv("HEALTHCARE_GENAI_API_KEY", "")

app = FastAPI(
    title="Hospital Management Demo API",
    description="A learning/demo hospital application using synthetic data only.",
    version="1.0.0",
)

app.mount("/static", StaticFiles(directory=str(ROOT / "static")), name="static")


@contextmanager
def get_db():
    DB_PATH.parent.mkdir(parents=True, exist_ok=True)
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    try:
        yield conn
        conn.commit()
    finally:
        conn.close()


def init_db():
    with get_db() as conn:
        conn.execute("""
            CREATE TABLE IF NOT EXISTS patients (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                patient_number TEXT NOT NULL UNIQUE,
                full_name TEXT NOT NULL,
                age INTEGER NOT NULL,
                gender TEXT NOT NULL,
                phone TEXT NOT NULL DEFAULT '',
                created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP
            )
        """)
        count = conn.execute("SELECT COUNT(*) AS n FROM patients").fetchone()["n"]
        if count == 0:
            conn.executemany(
                """INSERT INTO patients
                   (patient_number, full_name, age, gender, phone)
                   VALUES (?, ?, ?, ?, ?)""",
                [
                    ("HSP-1001", "Aarav Sharma", 42, "Male", "9000000001"),
                    ("HSP-1002", "Meera Iyer", 35, "Female", "9000000002"),
                    ("HSP-1003", "Kabir Rao", 61, "Male", "9000000003"),
                ],
            )


@app.on_event("startup")
def startup():
    init_db()


class PatientCreate(BaseModel):
    full_name: str = Field(min_length=2, max_length=100)
    age: int = Field(ge=0, le=120)
    gender: str = Field(pattern="^(Male|Female|Other)$")
    phone: str = Field(default="", max_length=25)


class GenAIQuestion(BaseModel):
    question: str = Field(min_length=3, max_length=1000)


@app.get("/", include_in_schema=False)
def home():
    return FileResponse(ROOT / "static" / "index.html")


@app.get("/health")
def health():
    return {"status": "ok", "application": "hospital-management-demo"}


@app.get("/api/patients")
def list_patients(search: Optional[str] = Query(default=None, max_length=100)):
    with get_db() as conn:
        if search:
            rows = conn.execute(
                """SELECT * FROM patients
                   WHERE patient_number LIKE ? OR full_name LIKE ?
                   ORDER BY id DESC""",
                (f"%{search}%", f"%{search}%"),
            ).fetchall()
        else:
            rows = conn.execute("SELECT * FROM patients ORDER BY id DESC").fetchall()
    return [dict(row) for row in rows]


@app.post("/api/patients", status_code=201)
def create_patient(patient: PatientCreate):
    with get_db() as conn:
        next_id = conn.execute(
            "SELECT COALESCE(MAX(id), 0) + 1 AS n FROM patients"
        ).fetchone()["n"]
        patient_number = f"HSP-{1000 + next_id}"
        try:
            cur = conn.execute(
                """INSERT INTO patients
                   (patient_number, full_name, age, gender, phone)
                   VALUES (?, ?, ?, ?, ?)""",
                (patient_number, patient.full_name, patient.age,
                 patient.gender, patient.phone),
            )
        except sqlite3.IntegrityError:
            raise HTTPException(status_code=409, detail="Could not create patient record.")
        row = conn.execute(
            "SELECT * FROM patients WHERE id = ?", (cur.lastrowid,)
        ).fetchone()
    return dict(row)


@app.get("/api/dashboard")
def dashboard():
    with get_db() as conn:
        total = conn.execute("SELECT COUNT(*) AS n FROM patients").fetchone()["n"]
        by_gender = conn.execute(
            "SELECT gender, COUNT(*) AS total FROM patients GROUP BY gender"
        ).fetchall()
    return {
        "total_patients": total,
        "gender_breakdown": [dict(row) for row in by_gender],
        "data_notice": "Synthetic demonstration records only",
    }


@app.post("/api/genai/ask")
async def ask_healthcare_genai(payload: GenAIQuestion):
    """
    Server-side proxy: the browser sends a question to this app.
    This app forwards it to Healthcare GenAI and keeps the API key on the server.
    """
    if not GENAI_API_KEY:
        raise HTTPException(
            status_code=503,
            detail=(
                "Healthcare GenAI API key is not configured. "
                "Set HEALTHCARE_GENAI_API_KEY in the server environment."
            ),
        )

    url = f"{GENAI_BASE_URL}/ask"
    headers = {
        "accept": "*/*",
        "x-api-key": GENAI_API_KEY,
        "Content-Type": "application/json",
    }
    try:
        async with httpx.AsyncClient(timeout=90.0) as client:
            response = await client.post(
                url,
                headers=headers,
                json={"text": payload.question},
            )
    except httpx.TimeoutException:
        raise HTTPException(status_code=504, detail="Healthcare GenAI timed out.")
    except httpx.RequestError:
        raise HTTPException(status_code=502, detail="Could not reach Healthcare GenAI.")

    if response.status_code in (401, 403):
        raise HTTPException(
            status_code=502,
            detail="Healthcare GenAI rejected the configured API key. Check server configuration.",
        )
    if response.status_code >= 400:
        raise HTTPException(
            status_code=502,
            detail=f"Healthcare GenAI returned HTTP {response.status_code}.",
        )

    try:
        result = response.json()
    except ValueError:
        result = {"raw_response": response.text}

    return {"upstream": "healthcare-genai", "result": result}


if __name__ == "__main__":
    import uvicorn
    uvicorn.run("app.main:app", host="127.0.0.1", port=8001, reload=True)
