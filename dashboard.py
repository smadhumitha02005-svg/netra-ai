import sqlite3
import streamlit as st
from google import genai

st.set_page_config(page_title="Netra AI", page_icon="🛡️", layout="wide")

st.markdown("""
<style>
.stApp {
    background: linear-gradient(135deg, #020617, #0f2a4a, #164e63);
    background-size: 200% 200%;
    animation: bgmove 8s ease infinite;
}
@keyframes bgmove {
    0% { background-position: 0% 50%; }
    50% { background-position: 100% 50%; }
    100% { background-position: 0% 50%; }
}
h1, h2, h3 { color: #0f2a4a !important; }
p, label, span { color: #111827 !important; }
input, textarea { color: #111827 !important; background: white !important; }
div[data-baseweb="select"] > div { background: white !important; color: #111827 !important; }
div[data-testid="stVerticalBlockBorderWrapper"] {
    background: rgba(255,255,255,0.96);
    border: 2px solid #22d3ee;
    border-radius: 18px;
    padding: 16px;
    box-shadow: 0 0 18px rgba(34,211,238,0.45);
    animation: fadein 0.7s ease;
}
@keyframes fadein {
    from { opacity: 0; transform: translateY(14px); }
    to { opacity: 1; transform: translateY(0); }
}
button {
    border-radius: 12px !important;
    transition: transform 0.2s ease;
}
button:hover { transform: scale(1.05); }
.hero {
    text-align: center;
    color: white;
    padding: 22px 10px;
}
.hero h1 {
    color: white !important;
    font-size: 52px;
    text-shadow: 0 0 18px #22d3ee;
    margin: 4px;
}
.hero p { color: #cffafe !important; font-size: 18px; }
.dolls {
    font-size: 46px;
    animation: floaty 2s ease-in-out infinite;
}
@keyframes floaty {
    0%, 100% { transform: translateY(0); }
    50% { transform: translateY(-10px); }
}
.siren {
    font-size: 28px;
    animation: blink 1s infinite;
}
@keyframes blink {
    0%, 100% { opacity: 1; }
    50% { opacity: 0.25; }
}
</style>

<div class="hero">
    <div class="dolls">👮‍♀️ 🕵️ 🤖 🛡️</div>
    <h1>Netra AI</h1>
    <p>Police Honeypot Dashboard • Team Aran</p>
    <div class="siren">🚨 Cyber Crime Wing 🚨</div>
</div>
""", unsafe_allow_html=True)

db = sqlite3.connect("netra.db", check_same_thread=False)
db.execute("CREATE TABLE IF NOT EXISTS cases (detail TEXT PRIMARY KEY, scam_type TEXT)")
db.execute("INSERT OR IGNORE INTO cases VALUES (?, ?)",
           ("quickjob@okaxis", "Fake Part-Time Job"))
db.commit()

client = genai.Client(api_key=st.secrets["GEMINI_API_KEY"])

if "messages" not in st.session_state:
    st.session_state.messages = []
if "stopped" not in st.session_state:
    st.session_state.stopped = False
if "matches" not in st.session_state:
    st.session_state.matches = []
if "checked" not in st.session_state:
    st.session_state.checked = []

left, right = st.columns([1, 2])

with left:
    with st.container(border=True):
        st.subheader("👮 Officer Control")
        persona = st.selectbox("Select Persona", [
            "Student - Part Time Job", "Loan Applicant", "Bank Customer",
            "Investor", "Parcel Receiver",
        ])
        approved = st.checkbox("Officer Approve")
        if st.button("🛑 Stop Chat"):
            st.session_state.stopped = True
        if st.button("🔄 Start Again"):
            st.session_state.stopped = False
            st.session_state.messages = []
            st.session_state.matches = []
            st.session_state.checked = []
        if not approved:
            st.warning("Chat will start after officer approval")
        if st.session_state.stopped:
            st.error("Chat stopped by officer")

with right:
    with st.container(border=True):
        st.subheader("💬 Live Chat")
        with st.form("chat_form", clear_on_submit=True):
            scammer_message = st.text_input("Enter scammer message")
            send = st.form_submit_button("Send ➤")
        if send and approved and not st.session_state.stopped:
            st.session_state.messages.append("Scammer: " + scammer_message)
            history = "\n".join(st.session