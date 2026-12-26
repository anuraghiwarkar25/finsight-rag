import re
from pathlib import Path

import uvicorn
from fastapi import BackgroundTasks, FastAPI, File, Form, HTTPException, UploadFile
from fastapi.responses import FileResponse
from pydantic import BaseModel

from extract import extract_company, load_all, save_company
from ingest import ingest_pdf
from rag import ask, get_companies

MAX_SIZE = 50 * 1024 * 1024  # 50 MB
app = FastAPI(title="FinSight")
status = {"running": False, "company": "", "step": "", "percent": 0, "error": ""}


class Question(BaseModel):
    question: str
    company: str | None = None


# 1. Page dikhao
@app.get("/")
def home():
    return FileResponse("web/index.html")


# 2. Saari companies aur unke numbers do
@app.get("/api/companies")
def companies():
    details = load_all()
    return {name: details.get(name) for name in get_companies()}


# 3. Sawaal lo, jawab do
@app.post("/api/ask")
def ask_question(body: Question):
    try:
        return {"answer": ask(body.question, body.company)}
    except Exception as error:
        print("Ask failed:", error)
        raise HTTPException(500, "The AI did not answer. Is Ollama running?")


# 4. Nayi PDF lo aur padhna shuru karo
@app.post("/api/upload")
def upload(
    tasks: BackgroundTasks,
    company: str = Form(),
    year: str = Form(),
    file: UploadFile = File(),
):
    if status["running"]:
        raise HTTPException(409, "Another report is being read. Please wait.")
    if not re.fullmatch(r"[A-Za-z]{2,30}", company):
        raise HTTPException(400, "Company name must be one word, letters only.")
    if not re.fullmatch(r"20\d\d", year):
        raise HTTPException(400, "Year must look like 2024.")
    content = file.file.read(MAX_SIZE + 1)
    if len(content) > MAX_SIZE:
        raise HTTPException(400, "The PDF is larger than 50 MB.")
    if not content.startswith(b"%PDF"):
        raise HTTPException(400, "This file is not a PDF.")

    status.update(running=True, company=company, step="Starting", percent=0, error="")
    tasks.add_task(read_report, Path("data") / f"{year}_{company}.pdf", content)
    return {"message": "Started"}


# 5. Page yahan se progress poochta hai
@app.get("/api/status")
def get_status():
    return status


def read_report(pdf_file, content):
    is_new = not pdf_file.exists()
    try:
        pdf_file.write_bytes(content)
        ingest_pdf(pdf_file, lambda step, percent: status.update(step=step, percent=int(percent * 0.7)))
    except Exception as error:
        print("Upload failed:", error)
        status["error"] = str(error)
        if is_new:
            pdf_file.unlink(missing_ok=True)
        status["running"] = False
        return

    # Chat ab chalegi. Numbers na milein toh bhi report rehne do.
    try:
        details = extract_company(pdf_file, lambda step, percent: status.update(step=step, percent=percent))
        save_company(status["company"], details)
        status.update(step="Done", percent=100)
    except Exception as error:
        print("Numbers failed:", error)
        status["error"] = f"The report is saved and chat works, but: {error}"
    finally:
        status["running"] = False


if __name__ == "__main__":
    uvicorn.run(app, host="127.0.0.1", port=8000)
