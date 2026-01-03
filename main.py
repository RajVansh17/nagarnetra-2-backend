from fastapi import FastAPI, UploadFile, File, Header, HTTPException
from firebase_admin import auth
import google.generativeai as genai
from dotenv import load_dotenv
from fastapi.middleware.cors import CORSMiddleware
from fastapi import UploadFile, File
from PIL import Image
import io
import os
import json

import firebase_admin_init  # initializes Firebase Admin

load_dotenv()


app = FastAPI()

app.add_middleware(
    CORSMiddleware,
    allow_origins=[
        "http://localhost:3000",
        "http://localhost:5173"
    ],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)
genai.configure(api_key=os.getenv("GEMINI_API_KEY"))

@app.post("/detect")
async def detect_issue(image: UploadFile = File(...)):
    # Temporary stub so frontend does not crash
    return {
        "detections": [],
        "primary_issue": "Civic Issue",
        "ai": {
            "description_en": "Issue detected from image",
            "why_it_matters": "This issue impacts public safety",
            "severity_level": "Medium"
        }
    }


# ------------------ AUTH ------------------

def verify_firebase_token(auth_header: str):
    if not auth_header or not auth_header.startswith("Bearer "):
        raise HTTPException(status_code=401, detail="Missing token")

    token = auth_header.split(" ")[1]

    try:
        return auth.verify_id_token(token)
    except Exception:
        raise HTTPException(status_code=401, detail="Invalid token")


# ------------------ GEMINI ------------------

def analyze_image_with_gemini(image_bytes: bytes):
    image = Image.open(io.BytesIO(image_bytes))

    model = genai.GenerativeModel("gemini-1.5-flash")

    prompt = """
    You are a civic issue classification system.

    Analyze the image and return ONLY valid JSON:

    {
      "issueType": "string",
      "urgencyScore": number (1-10),
      "description": "string",
      "aiAnalysis": "string"
    }
    """

    response = model.generate_content([prompt, image])

    try:
        return json.loads(response.text)
    except Exception:
        raise HTTPException(
            status_code=500,
            detail="Gemini returned invalid JSON"
        )


# ------------------ API ------------------

@app.post("/analyze-issue")
async def analyze_issue(image: UploadFile = File(...)):
    try:
        image_bytes = await image.read()
        image = Image.open(io.BytesIO(image_bytes))

        model = genai.GenerativeModel("gemini-1.5-flash")

        prompt = """
        Analyze the civic issue in the image and return JSON:
        {
          "issueType": "string",
          "urgencyScore": number,
          "description": "string",
          "aiAnalysis": "string"
        }
        """

        response = model.generate_content([prompt, image])

        return json.loads(response.text)

    except Exception as e:
        # 🔥 THIS ensures CORS headers are still applied
        return {
            "issueType": "Unknown",
            "urgencyScore": 1,
            "description": "AI analysis failed",
            "aiAnalysis": str(e),
        }
