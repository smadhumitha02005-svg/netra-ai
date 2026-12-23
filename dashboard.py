import sqlite3
import streamlit as st
from google import genai

st.set_page_config(page_title="Netra AI", page_icon="🛡️", layout="wide")

st.markdown("""
<style>
.stApp { background: linear-gradient(135deg, #dbeafe, #eff6ff); }
h1, h2, h3 { color: #0f2a4a !important; }
p, label, span { color: #111827 !important; }
input, textarea { color: #111827 !important; background: white !important; }
div[data-baseweb="select"] > div { background: white !important; color: #111827 !important; }
div[data-testid="stVerticalBlockBorderWrapper"] {
    background: white; border-radius: 16px; padding: 16px;
    box-shadow: 0 4px 14px rgba(0,0,0,0.12);
}
button { border-radius: 10px !important; }
</style>
""", unsafe_allow_html=True)

# Database
db = sqlite3.connect("netra.db", check_same_thread=False)
db.execute("CREATE TABLE IF NOT EXISTS cases (detail TEXT PRIMARY KEY, scam_type TEXT)")
db.execute("INSERT OR IGNORE INTO cases VALUES (?, ?)",
           ("quickjob@okaxis", "Fake Part-Time Job"))
db.commit()

st.title("🛡️ Netra AI")
st.caption("Police Honeypot Dashboard • Team Aran")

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
        st.subheader("Officer Control")
        persona = st.selectbox("Persona select pannu", [
            "Student - Part Time Job", "Loan Applicant", "Bank Customer",
            "Investor", "Parcel Receiver",
        ])
        approved = st.checkbox("Officer Approve")
        if st.button("Stop Chat"):
            st.session_state.stopped = True
        if st.button("Start Again"):
            st.session_state.stopped = False
            st.session_state.messages = []
            st.session_state.matches = []
            st.session_state.checked = []
        if not approved:
            st.warning("Officer approve panna apram dhaan chat start aagum")
        if st.session_state.stopped:
            st.error("Chat stopped by officer")

with right:
    with st.container(border=True):
        st.subheader("💬 Live Chat")
        with st.form("chat_form", clear_on_submit=True):
            scammer_message = st.text_input("Scammer message type pannu")
            send = st.form_submit_button("Send")
        if send and approved and not st.session_state.stopped:
            st.session_state.messages.append("Scammer: " + scammer_message)
            history = "\n".join(st.session_state.messages)
            prompt = (
                "You are a fake " + persona + " persona in a police honeypot demo. "
                "Reply in short simple Tanglish. Ask natural questions so the "
                "scammer reveals UPI, phone, Telegram or bank details. Never pay "
                "money, never share OTP, never say you are AI or police. "
                "One short reply only.\n\n" + history + "\nPersona:"
            )
            try:
                result = client.interactions.create(
                    model="gemini-3.5-flash-lite", input=prompt)
                reply = result.output_text.strip()
            except Exception:
                reply = "Seri anna, apram enna pannanum?"
            st.session_state.messages.append("Persona: " + reply)
        for message in st.session_state.messages:
            if message.startswith("Scammer:"):
                st.error(message)
            else:
                st.success(message)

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

# Check old database first, then save new details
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
            st.write("-", detail)
            if detail in st.session_state.matches:
                st.warning("MATCH: " + detail + " pazhaya case-la irukku!")
            else:
                st.success("Pudhu detail database-la save aayiduchu")

with col2:
    with st.container(border=True):
        st.subheader("🕸️ Link Graph")
        graph = (
            'digraph { bgcolor="white"; '
            'node [shape=ellipse, style=filled, fillcolor="#dbeafe", '
            'color="#1d4ed8", fontcolor="#111827", fontsize=14]; '
            'Suspect [fillcolor="#fecaca", color="#dc2626"]; '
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
        report = "Netra AI Report\nScam Type: " + scam_type + "\n" + "\n".join(extracted)
        st.download_button("Download Report", report, "report.txt")

with st.container(border=True):
    st.subheader("🗄️ Database-la irukka details")
    rows = db.execute("SELECT detail, scam_type FROM cases").fetchall()
    for detail, saved_type in rows:
        st.write("-", detail, "|", saved_type)