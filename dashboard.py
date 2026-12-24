import sqlite3
from datetime import datetime
from zoneinfo import ZoneInfo
import streamlit as st
from google import genai

st.set_page_config(page_title="Netra AI", page_icon="🛡️", layout="wide")

st.markdown("""
<style>
@import url('https://fonts.googleapis.com/css2?family=Poppins:wght@400;600;800&display=swap');
* { font-family: 'Poppins', sans-serif !important; }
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
h2, h3 {
    color: #ffffff !important;
    font-weight: 800 !important;
    letter-spacing: 0.4px;
    border-bottom: 3px solid #22d3ee;
    padding-bottom: 6px;
}
p, label, span { color: #ffffff !important; font-size: 16px; }
button p, button span { color: #111827 !important; }
div[data-testid="stAlert"] p { color: #111827 !important; }
input, textarea { color: #111827 !important; background: white !important; }
div[data-baseweb="select"] > div { background: white !important; color: #111827 !important; }
div[data-testid="stVerticalBlockBorderWrapper"] {
    background: linear-gradient(160deg, #ffffff, #e0f2fe);
    border: 2px solid #38bdf8;
    border-radius: 20px;
    padding: 18px;
    box-shadow: 0 8px 24px rgba(2,132,199,0.35);
    animation: fadein 0.7s ease;
}
@keyframes fadein {
    from { opacity: 0; transform: translateY(14px); }
    to { opacity: 1; transform: translateY(0); }
}
button { border-radius: 12px !important; transition: transform 0.2s ease; }
button:hover { transform: scale(1.05); }
.hero { text-align: center; color: white; padding: 22px 10px; }
.hero h1 {
    color: white !important;
    font-size: 52px;
    text-shadow: 0 0 18px #22d3ee;
    margin: 4px;
}
.hero p { color: #cffafe !important; font-size: 18px; }
.dolls { font-size: 46px; animation: floaty 2s ease-in-out infinite; }
@keyframes floaty {
    0%, 100% { transform: translateY(0); }
    50% { transform: translateY(-10px); }
}
.siren { font-size: 28px; animation: blink 1s infinite; }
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
            history = chr(10).join(st.session_state.messages)
            prompt = (
                "You are a fake " + persona + " persona in a police honeypot demo. "
                "Reply in the same language as the scammer: Tamil, English or Tanglish. "
                "Keep it short and natural. Ask questions so the scammer reveals "
                "UPI, phone, Telegram or bank details. Never pay money, never share "
                "OTP, never say you are AI or police. One short reply only. "
                + history + " Persona:"
            )
            try:
                result = client.interactions.create(
                    model="gemini-3.5-flash-lite", input=prompt)
                reply = result.output_text.strip()
            except Exception:
                reply = "Okay, what should I do next?"
            st.session_state.messages.append("Persona: " + reply)
        for message in st.session_state.messages:
            if message.startswith("Scammer:"):
                st.error("🦹 " + message)
            else:
                st.success("🤖 " + message)

all_text = " ".join(st.session_state.messages).lower()
if "loan" in all_text:
    scam_type = "Fake Loan"
elif "otp" in all_text or "kyc" in all_text or "bank" in all_text:
    scam_type = "OTP / Bank Fraud"
elif "invest" in all_text or "crypto" in all_text or "trading" in all_text:
    scam_type = "Fake Investment"
elif "parcel" in all_text or "courier" in all_text or "customs" in all_text:
    scam_type = "Courier Fraud"
elif "job" in all_text:
    scam_type = "Fake Part-Time Job"
else:
    scam_type = "-"

extracted = []
for message in st.session_state.messages:
    for word in message.split():
        word = word.strip(",.")
        if "@" in word and word not in extracted:
            extracted.append(word)
        if word.isdigit() and len(word) >= 10 and word not in extracted:
            extracted.append(word)

for detail in extracted:
    if detail not in st.session_state.checked:
        found = db.execute(
            "SELECT detail FROM cases WHERE detail = ?", (detail,)).fetchone()
        if found:
            st.session_state.matches.append(detail)
        db.execute("INSERT OR IGNORE INTO cases VALUES (?, ?)",
                   (detail, scam_type))
        db.commit()
        st.session_state.checked.append(detail)

col1, col2, col3 = st.columns(3)

with col1:
    with st.container(border=True):
        st.subheader("🔎 Extracted Details")
        for detail in extracted:
            st.write("📌", detail)
            if detail in st.session_state.matches:
                st.warning("🚨 MATCH: " + detail + " found in an old case!")
            else:
                st.success("✅ New detail saved to database")

with col2:
    with st.container(border=True):
        st.subheader("🕸️ Link Graph")
        graph = (
            'digraph { layout=neato; bgcolor="white"; '
            'node [shape=box, style="rounded,filled", fillcolor="#dbeafe", '
            'color="#0284c7", fontcolor="#111827", fontsize=13]; '
            'edge [color="#0891b2", penwidth=2]; '
            'Suspect [shape=circle, width=1.3, fillcolor="#fecaca", '
            'color="#dc2626", fontsize=16]; '
            '"Old Case" [fillcolor="#bbf7d0", color="#16a34a"]; '
        )
        for detail in extracted:
            graph += 'Suspect -> "' + detail + '"; '
            if detail in st.session_state.matches:
                graph += '"' + detail + '" -> "Old Case"; '
        graph += "}"
        st.graphviz_chart(graph)

with col3:
    with st.container(border=True):
        st.subheader("👤 Suspect Profile")
        st.metric("Scam Type", scam_type)
        st.write("Persona:", persona)
        now = datetime.now(ZoneInfo("Asia/Kolkata")).strftime("%d %b %Y, %I:%M %p IST")
        report = ("Netra AI Report" + chr(10) + "Generated: " + now + chr(10)
                  + "Scam Type: " + scam_type + chr(10) + chr(10).join(extracted))
        st.download_button("📄 Download Report", report, "report.txt")

with st.container(border=True):
    st.subheader("🗄️ Saved Database Details")
    rows = db.execute("SELECT detail, scam_type FROM cases").fetchall()
    for detail, saved_type in rows:
        col_a, col_b = st.columns([4, 1])
        col_a.write("💾 " + detail + " | " + saved_type)
        if col_b.button("🗑️ Delete", key="delete_" + detail):
            db.execute("DELETE FROM cases WHERE detail = ?", (detail,))
            db.commit()
            st.rerun()
