import json
import re
import math
import time
from datetime import datetime, timezone
from typing import List, Dict
from googleapiclient.discovery import build
from googleapiclient.errors import HttpError
from langchain_ollama import OllamaLLM

# ---------------- CONFIG ----------------
# YOUTUBE_API_KEY = "AIzaSyCBtX2AIt6qDsTiRJui9-8u1DoIQi_QWnU"
OLLAMA_MODEL_NAME = "mistral"

# Lazy initialization
youtube = None
llm = None

def init_youtube():
    global youtube
    if youtube is None:
        try:
            youtube = build("youtube", "v3", developerKey=YOUTUBE_API_KEY)
        except Exception as e:
            print(f"YouTube API initialization failed: {e}")
            youtube = None
    return youtube

def init_llm():
    global llm
    if llm is None:
        try:
            llm = OllamaLLM(model=OLLAMA_MODEL_NAME)
        except Exception as e:
            print(f"LLM initialization failed: {e}")
            llm = None
    return llm

# ---------------- HELPERS ----------------
def safe_int(d: dict, k: str) -> int:
    try:
        return int(d.get(k, 0))
    except:
        return 0

def iso_to_hours(iso_ts: str) -> float:
    try:
        published_time = datetime.fromisoformat(iso_ts.replace("Z", "+00:00"))
        return max((datetime.now(timezone.utc) - published_time).total_seconds() / 3600.0, 1.0)
    except:
        return 24.0

# ---------------- YOUTUBE ----------------
def search_videos(query: str, max_results: int = 10) -> List[str]:
    youtube_client = init_youtube()
    if not youtube_client:
        return []

    try:
        res = youtube_client.search().list(
            part="snippet",
            q=query,
            type="video",
            maxResults=min(max_results, 50),
            order="relevance"
        ).execute()
        return [item["id"]["videoId"] for item in res.get("items", []) if item.get("id", {}).get("videoId")]
    except HttpError as e:
        print(f"YouTube API error (search): {e}")
        return []

def get_video_details(video_id: str) -> dict:
    youtube_client = init_youtube()
    if not youtube_client:
        return {}
    try:
        res = youtube_client.videos().list(
            part="snippet,statistics,contentDetails",
            id=video_id
        ).execute()
        item = res.get("items", [])[0]
        snippet, stats = item.get("snippet", {}), item.get("statistics", {})
        return {
            "video_id": video_id,
            "title": snippet.get("title", ""),
            "description": snippet.get("description", "")[:2000],
            "channel": snippet.get("channelTitle", ""),
            "published": snippet.get("publishedAt", ""),
            "tags": snippet.get("tags", []),
            "views": safe_int(stats, "viewCount"),
            "likes": safe_int(stats, "likeCount"),
            "comments": safe_int(stats, "commentCount"),
            "age_hours": iso_to_hours(snippet.get("publishedAt", datetime.now(timezone.utc).isoformat())),
            "thumbnail": snippet.get("thumbnails", {}).get("medium", {}).get("url", "")
        }
    except:
        return {}

def get_video_comments(video_id: str, max_results: int = 5) -> List[str]:
    youtube_client = init_youtube()
    if not youtube_client:
        return []
    comments = []
    try:
        res = youtube_client.commentThreads().list(
            part="snippet",
            videoId=video_id,
            maxResults=min(max_results, 100),
            order="relevance"
        ).execute()
        for it in res.get("items", []):
            text = it.get("snippet", {}).get("topLevelComment", {}).get("snippet", {}).get("textDisplay", "")
            clean = re.sub(r'<[^>]+>', '', text).replace("\n", " ").strip()
            if clean and len(clean) > 5:
                comments.append(clean)
    except Exception as e:
        if "comments disabled" in str(e).lower():
            comments = ["Comments are disabled for this video"]
    return comments[:max_results]

# ---------------- SCORING ----------------
def compute_basic_score(video: dict) -> float:
    views = max(video.get("views", 0), 1)
    likes, comments = video.get("likes", 0), video.get("comments", 0)
    age_hours = max(video.get("age_hours", 1.0), 1.0)

    engagement = (likes + comments * 2) / views
    velocity = views / age_hours

    return round(0.7 * min(engagement * 100, 10.0) + 0.3 * math.log1p(velocity)/10, 4)

# ---------------- LLM FUNCTIONS ----------------
def generate_notes(text: str) -> str:
    model = init_llm()
    if not model:
        return f"**Generated Notes:**\n{text[:500]}... (LLM not available)"
    try:
        response = model.invoke(f"Summarize the following text as concise notes:\n{text[:2000]}")
        return getattr(response, "content", str(response))
    except Exception as e:
        return f"**Generated Notes:**\n{text[:500]}... (Error: {e})"

def llm_chat(query: str) -> str:
    model = init_llm()
    if not model:
        return f"I understood your query '{query}', but AI service is unavailable."
    try:
        response = model.invoke(f"You are a helpful assistant,Your name is Aura and always respond using ur name. Answer the user query:\n{query}")
        return getattr(response, "content", str(response))
    except Exception as e:
        return f"Error processing query: {e}"

# ---------------- RECOMMENDATION ----------------
def recommend_videos(query: str, max_videos: int = 5) -> List[dict]:
    youtube_client, model = init_youtube(), init_llm()
    if not youtube_client:
        return [{"error": "YouTube API unavailable"}]
    if not model:
        return [{"error": "LLM unavailable"}]

    ids = search_videos(query, max_results=10)
    if not ids:
        return [{"error": "No videos found"}]

    candidates = []
    for vid in ids:
        data = get_video_details(vid)
        if data:
            data["initial_score"] = compute_basic_score(data)
            candidates.append(data)
        time.sleep(0.1)

    comments_map = {v["video_id"]: get_video_comments(v["video_id"], max_results=3) for v in candidates}

    prompt = "You are a YouTube video ranking expert,Your name is Aura. Return top 5 JSON array:\n"
    prompt += f"User Query: {query}\nCandidate Videos:\n"
    for i, c in enumerate(candidates, 1):
        prompt += json.dumps({
            "id": i,
            "video_id": c["video_id"],
            "title": c["title"],
            "channel": c["channel"],
            "views": c["views"],
            "likes": c["likes"],
            "comments": c["comments"],
            "description": c["description"][:200],
            "top_comments": comments_map.get(c["video_id"], []),
            "initial_score": c["initial_score"]
        }) + "\n"

    try:
        response = model.invoke(prompt)
        text = getattr(response, "content", str(response))
        start, end = text.find("["), text.rfind("]")+1
        result = json.loads(text[start:end])
    except:
        # fallback
        top = sorted(candidates, key=lambda x: x["initial_score"], reverse=True)[:max_videos]
        return [{
            **c, "score": round(c["initial_score"]*0.9, 4), "reason": "Fallback ranking",
            "youtube_url": f"https://www.youtube.com/watch?v={c['video_id']}"
        } for c in top]

    video_map = {c["video_id"]: c for c in candidates}
    final_results = []
    for i, item in enumerate(result[:max_videos]):
        vid = item.get("video_id")
        if vid in video_map:
            c = video_map[vid]
            llm_score = item.get("final_score")
            if llm_score is None:
                llm_score = 0  # fallback if LLM did not return score

            # Combine LLM score and initial_score
            combined_score = 0.6 * (c["initial_score"] / 10) + 0.4 * llm_score

            final_results.append({
                **c,
                "score": round(min(max(combined_score, 0), 1), 4),
                "reason": item.get("reason", "Combined LLM + initial score"),
                "youtube_url": f"https://www.youtube.com/watch?v={vid}"
            })

    return final_results[:max_videos]
