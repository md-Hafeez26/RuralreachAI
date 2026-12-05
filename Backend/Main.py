
import os
from pathlib import Path

from dotenv import load_dotenv
from fastapi import FastAPI, File, HTTPException, UploadFile
from fastapi.responses import FileResponse
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel
from pypdf import PdfReader
import requests

load_dotenv()

ROOT = Path(__file__).resolve().parent.parent
app = FastAPI(title="RuralReach AI")

ANSWERS = {
    "general": "Welcome to RuralReach AI! Ask me about rural services.",
    "government": "I can help explain government schemes. Please verify eligibility and application details on official government websites.",
    "agriculture": "Tell me your crop, location and farming problem. Consult a local agriculture officer for treatment decisions.",
    "education": "I can help you explore scholarships, courses and educational opportunities.",
    "healthcare": "I provide general health information, not medical diagnosis. Contact a healthcare professional for medical advice.",
    "employment": "I can help with resumes, career planning and interview preparation."
}

KEYWORDS = {
    "government": ["scheme", "government", "அரசு"],
    "agriculture": ["crop", "farm", "soil", "விவசாயம்"],
    "education": ["scholarship", "college", "course", "கல்வி"],
    "healthcare": ["health", "hospital", "doctor", "மருத்துவம்"],
    "employment": ["job", "career", "resume", "வேலை"]
}

class ChatRequest(BaseModel):
    message: str
    language: str = "en"
    module: str = "general"


def choose_module(message, selected):
    if selected in ANSWERS and selected != "general":
        return selected

    message = message.lower()

    for module, words in KEYWORDS.items():
        if any(word in message for word in words):
            return module

    return "general"


def ask_gemini(message, language, module):
    key = os.getenv("GEMINI_API_KEY", "").strip()

    if not key:
        return None

    model = os.getenv("GEMINI_MODEL", "gemini-2.0-flash")

    prompt = f"""
    You are RuralReach AI.
    Answer in {"Tamil" if language == "ta" else "English"}.
    Topic: {module}.
    Use simple language.
    Never invent government scheme rules or medical facts.
    Mention when official verification is required.

    User question: {message}
    """

    try:
        url = f"https://generativelanguage.googleapis.com/v1beta/models/{model}:generateContent"

        response = requests.post(
            url,
            params={"key": key},
            json={
                "contents": [
                    {"parts": [{"text": prompt}]}
                ]
            },
            timeout=25
        )

        response.raise_for_status()

        return response.json()["candidates"][0]["content"]["parts"][0]["text"]

    except Exception:
        return None


@app.get("/api/health")
def health():
    return {"status": "ok"}


@app.post("/api/chat")
def chat(request: ChatRequest):

    message = request.message.strip()

    if not message:
        raise HTTPException(400, "Please enter a question.")

    if len(message) > 4000:
        raise HTTPException(400, "Question is too long.")

    language = "ta" if request.language == "ta" else "en"

    module = choose_module(message, request.module)

    answer = ask_gemini(message, language, module)

    mode = "gemini" if answer else "demo"

    if not answer:
        if language == "ta":
            answer = "RuralReach AI-க்கு வரவேற்கிறோம்! உங்கள் கேள்வியை எளிய முறையில் கேளுங்கள்."
        else:
            answer = ANSWERS[module]

    return {
        "answer": answer,
        "module": module,
        "mode": mode
    }


@app.post("/api/document")
async def document(file: UploadFile = File(...)):

    filename = file.filename or "document"
    extension = Path(filename).suffix.lower()

    if extension not in [".pdf", ".txt"]:
        raise HTTPException(400, "Only PDF and TXT files are supported.")

    data = await file.read()

    if len(data) > 5 * 1024 * 1024:
        raise HTTPException(400, "Maximum file size is 5 MB.")

    try:
        if extension == ".txt":
            extracted_text = data.decode("utf-8", errors="replace")
        else:
            temp_file = ROOT / "temporary_upload.pdf"
            temp_file.write_bytes(data)

            try:
                reader = PdfReader(str(temp_file))
                extracted_text = "\n".join(
                    page.extract_text() or "" for page in reader.pages
                )
            finally:
                temp_file.unlink(missing_ok=True)

    except Exception:
        raise HTTPException(400, "Unable to read document.")

    if not extracted_text.strip():
        raise HTTPException(400, "No readable text found.")

    return {
        "filename": filename,
        "text": extracted_text[:12000]
    }


app.mount(
    "/static",
    StaticFiles(directory=ROOT / "frontend"),
    name="static"
)


@app.get("/")
def home():
    return FileResponse(ROOT / "frontend" / "index.html")
