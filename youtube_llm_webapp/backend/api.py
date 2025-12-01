from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel
from backend.utils import llm_chat, generate_notes, recommend_videos

app = FastAPI()

# CORS for frontend
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_methods=["*"],
    allow_headers=["*"]
)

# ---------------- MODELS ----------------
class ChatRequest(BaseModel):
    query: str

class NotesRequest(BaseModel):
    conversation: str

class YouTubeRequest(BaseModel):
    query: str

# ---------------- ENDPOINTS ----------------
@app.post("/chat")
def chat(req: ChatRequest):
    return {"response": llm_chat(req.query)}

@app.post("/generate_notes")
def notes(req: NotesRequest):
    return {"notes": generate_notes(req.conversation)}

@app.post("/youtube_recommend")
def youtube_recommend(req: YouTubeRequest):
    return {"videos": recommend_videos(req.query)}
