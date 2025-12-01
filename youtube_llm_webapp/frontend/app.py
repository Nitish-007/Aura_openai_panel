# import streamlit as st
# import requests

# BACKEND_URL = "http://127.0.0.1:8000"

# st.set_page_config(page_title="AI Notes & YouTube Recommender", layout="wide")
# st.title("💬 AI Chat & Notes Generator")

# if "conversation" not in st.session_state:
#     st.session_state.conversation = ""

# # ---------------- Chat + Notes ----------------
# with st.expander("Chat + Notes"):
#     with st.form("chat_form"):
#         user_input = st.text_input("You:")
#         submitted = st.form_submit_button("Send")
#         if submitted and user_input:
#             resp = requests.post(f"{BACKEND_URL}/chat", json={"query": user_input}).json()
#             ai_response = resp.get("response", "")
#             st.session_state.conversation += f"\nYou: {user_input}\nAI: {ai_response}\n"

#     st.text_area("Conversation", st.session_state.conversation, height=300)

#     if st.button("Generate Notes"):
#         notes_resp = requests.post(f"{BACKEND_URL}/generate_notes", json={
#             "conversation": st.session_state.conversation
#         }).json()
#         st.text_area("Generated Notes", notes_resp.get("notes", ""), height=300)

# # ---------------- YouTube Recommendations ----------------
# with st.expander("YouTube Video Recommendations"):
#     yt_query = st.text_input("Enter topic for YouTube recommendations:")
#     if st.button("Fetch Videos") and yt_query:
#         yt_resp = requests.post(f"{BACKEND_URL}/youtube_recommend", json={"query": yt_query}).json()
#         for i, v in enumerate(yt_resp.get("videos", []), 1):
#             st.markdown(f"**{i}. {v.get('title')}**")
#             st.markdown(f"Channel: {v.get('channel')}")
#             st.markdown(f"Score: {v.get('score')}")
#             st.markdown(f"Reason: {v.get('reason')}")
#             st.markdown(f"[Watch on YouTube](https://www.youtube.com/watch?v={v.get('video_id')})\n---")
import streamlit as st
import requests

BACKEND_URL = "http://127.0.0.1:8000"

# ---------------- Page Config ----------------
st.set_page_config(
    page_title="SmartDiscussion: AI Notes & YouTube Recommender",
    layout="wide"
)

# ---------------- CSS for button and theme ----------------
st.markdown("""
    <style>
    div.stButton > button {
        background-color: #1F4E79;  /* Navy blue */
        color: white;
        border-radius: 8px;
        height: 40px;
        width: 150px;
        font-weight: bold;
        border: none;
    }
    div.stButton > button:hover {
        background-color: #3B75A2;  /* Lighter blue on hover */
        color: white;
    }
    .stTextInput>div>div>input {
        border-radius: 8px;
        height: 38px;
    }
    .stTextArea>div>div>textarea {
        border-radius: 8px;
    }
    </style>
""", unsafe_allow_html=True)

# ---------------- Sidebar ----------------
with st.sidebar:
    st.header("🤖 SmartDiscussion Agent")
    st.write(f"""
        **Purpose:** Shape your learning quickly through interactive discussion and smart note generation.

        **Features:**
        - AI-powered discussion (ChatGPT style)
        - Automatic notes generation from conversation
        - Smart YouTube video recommendations with ranking
        - Summarized comments for better context

        **Author:** Nitish R Naik  
        **College:** IIITDM Kancheepuram  
        **Department:** 4th Year, Computer Science Engineering 
        **Email:** nitishrnaik@gmail.com
    """)

# ---------------- Main Header ----------------
st.title("💬 SmartDiscussion")
st.markdown(
    "<p style='font-size:18px; color:#1F4E79;'>Interactive AI discussion + notes generation, and smart video references to enhance learning.</p>",
    unsafe_allow_html=True
)

# ---------------- Tabs for functionality ----------------
tab1, tab2 = st.tabs(["Discussion & Notes", "YouTube Video Reference"])

# ---------------- Tab 1: Discussion + Notes ----------------
with tab1:
    if "conversation" not in st.session_state:
        st.session_state.conversation = ""

    with st.form("chat_form"):
        user_input = st.text_input("You:", placeholder="Type your question here...")
        submitted = st.form_submit_button("Send")
        if submitted and user_input:
            try:
                resp = requests.post(f"{BACKEND_URL}/chat", json={"query": user_input}).json()
                ai_response = resp.get("response", "")
            except:
                ai_response = "Error: Could not connect to backend."
            st.session_state.conversation += f"\nYou: {user_input}\nAI (SmartDiscussion): {ai_response}\n"

    st.text_area("Conversation", st.session_state.conversation, height=300)

    if st.button("Generate Notes"):
        try:
            notes_resp = requests.post(f"{BACKEND_URL}/generate_notes", json={
                "conversation": st.session_state.conversation
            }).json()
            st.text_area("Generated Notes", notes_resp.get("notes", ""), height=300)
        except:
            st.error("Error generating notes. Backend might be down.")

# ---------------- Tab 2: YouTube Video Recommendation ----------------
with tab2:
    yt_query = st.text_input("Enter topic for YouTube recommendations:", placeholder="e.g., Machine Learning Basics")
    if st.button("Fetch Videos") and yt_query:
        try:
            yt_resp = requests.post(f"{BACKEND_URL}/youtube_recommend", json={"query": yt_query}).json()
            videos = yt_resp.get("videos", [])
            if not videos:
                st.warning("No videos found for this query.")
            for i, v in enumerate(videos, 1):
                st.markdown(f"**{i}. {v.get('title')}**")
                st.markdown(f"Channel: {v.get('channel')}")
                st.markdown(f"Score: {v.get('score')}")
                st.markdown(f"Reason: {v.get('reason')}")
                st.markdown(f"[Watch on YouTube](https://www.youtube.com/watch?v={v.get('video_id')})\n---")
        except Exception as e:
            st.error(f"Error fetching videos: {e}")

