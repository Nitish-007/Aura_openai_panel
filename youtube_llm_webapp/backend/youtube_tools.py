import json
from googleapiclient.discovery import build
import re
import math
from datetime import datetime, timezone
from llm_tools import llm  # LLM from above

YOUTUBE_API_KEY = "AIzaSyCBtX2AIt6qDsTiRJui9-8u1DoIQi_QWnU"
youtube = build("youtube", "v3", developerKey=YOUTUBE_API_KEY)

# -------------------------------
# Helper functions for scoring
# -------------------------------
def safe_int(d, k): return int(d.get(k, 0) or 0)
def iso_to_hours(iso_ts):
    try:
        dt = datetime.fromisoformat(iso_ts.replace("Z","+00:00"))
        return max((datetime.now(timezone.utc)-dt).total_seconds()/3600.0, 1.0)
    except: return 24.0

def search_videos(query: str, max_results: int = 20):
    req = youtube.search().list(part="snippet", q=query, type="video", maxResults=max_results)
    res = req.execute()
    return [item["id"]["videoId"] for item in res.get("items", []) if item.get("id", {}).get("videoId")]

def get_video_details(video_id: str):
    res = youtube.videos().list(part="snippet,statistics", id=video_id).execute()
    if not res.get("items"): return {}
    item = res["items"][0]
    s = item.get("snippet", {})
    st = item.get("statistics", {})
    return {
        "video_id": video_id,
        "title": s.get("title",""),
        "description": s.get("description","")[:2000],
        "channel": s.get("channelTitle",""),
        "published": s.get("publishedAt",""),
        "views": safe_int(st, "viewCount"),
        "likes": safe_int(st, "likeCount"),
        "comments": safe_int(st, "commentCount"),
        "age_hours": iso_to_hours(s.get("publishedAt", datetime.now(timezone.utc).isoformat()))
    }

def compute_basic_score(video):
    views = max(video.get("views",1),1)
    likes = video.get("likes",0)
    comments = video.get("comments",0)
    age = max(video.get("age_hours",1.0),1.0)
    engagement = (likes+comments*2)/views
    velocity = views/age
    return round(0.7*min(engagement*100,10) + 0.3*math.log1p(velocity)/10,4)

# -------------------------------
# Main recommendation function
# -------------------------------
def recommend_videos(query: str):
    video_ids = search_videos(query, max_results=20)
    videos = []
    for vid in video_ids:
        v = get_video_details(vid)
        if v:
            v["initial_score"] = compute_basic_score(v)
            videos.append(v)
    top10 = sorted(videos, key=lambda x:x["initial_score"], reverse=True)[:10]

    # LLM ranking prompt
    prompt = "You are a YouTube ranking expert. Pick top 5 from candidates below:\n"
    for v in top10:
        prompt += f"{v['title']} | {v['description'][:200]} | Views: {v['views']}\n"
    prompt += "\nReturn JSON array: [{'video_id':'','final_score':0.9,'reason':''},...]\n"
    try:
        response = llm.invoke(prompt)
        if hasattr(response,"content"): text = response.content
        else: text = str(response)
        # Extract JSON
        match = re.search(r'\[.*\]', text,re.DOTALL)
        if match:
            return json.loads(match.group(0))
        return top10[:5]
    except:
        return top10[:5]
