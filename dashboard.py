import re
import sqlite3
from collections import Counter
from datetime import datetime

import streamlit as st
from google import genai

st.set_page_config(page_title="Netra AI", page_icon="🛡️", layout="wide")

st.markdown("""
<style>
@import url('https://fonts.googleapis.com/css2?family=Poppins:wght@400;600;800&display=swap');
* { font-family: 'Poppins', sans-serif !important; }
.stApp { background: linear-gradient(135deg, #020617, #0f2a4a, #164e63); }
section[data-testid="stSidebar"] { background: #071a33; }
section[data-testid="stSidebar"] * { color: white !important; }
h2, h3 {
    color: #ffffff !important; font-weight: 800 !important;
    border-bottom: 3px solid #22d3ee; padding-bottom: 6px;
}
p, label, span { color: #ffffff !important; font-size: 16px; }
input, textarea { color: #111827 !important; background: white !important; }
div[data-baseweb="select"] > div { background: white !important; color: #111827 !important; }
div[data-baseweb="select"] span { color: #111827 !important; }
div[data-testid="stVerticalBlockBorderWrapper"] {
    background: rgba(8, 47, 73, 0.72);
    border: 2px solid #38bdf8; border-radius: 20px; padding: 18px;
    box-shadow: 0 8px 24px rgba(2,132,199,0.35);
}
button { border-radius: 12px !important; }
button p, button span { color: #111827 !important; }
div[data-testid="stAlert"] p { color: #111827 !important; }
div[data-testid="stMetric"] {
    background: rgba(255,255,255,0.10); border: 1px solid #38bdf8;
    border-radius: 16px; padding: 14px;
}
.hero { text-align: center; color: white; padding: 18px 10px; }
.hero h1 { color: white !important; font-size: 52px; text-shadow: 0 0 18px #22d3ee; margin: 4px; }
.hero p { color: #cffafe !important; font-size: 18px; }
.dolls { font-size: 42px; }
</style>
<div class="hero">
    <div class="dolls">👮‍♀️ 🕵️ 🤖 🛡️</div>
    <h1>NETRA AI</h1>
    <p>AI-Powered Cybercrime Investigation Support System • Team Aran</p>
</div>
""", unsafe_allow_html=True)

# ---------- Database ----------
db = sqlite3.connect("netra.db", check_same_thread=False)
db.execute("CREATE TABLE IF NOT EXISTS cases (detail TEXT PRIMARY KEY, scam_type TEXT)")
db.execute("INSERT OR IGNORE INTO cases VALUES (?, ?)",
           ("quickjob@okaxis", "Fake Part-Time Job"))
db.commit()

client = genai.Client(api_key=st.secrets["GEMINI_API_KEY"])

# ---------- Session ----------
defaults = {
    "messages": [], "stopped": False, "matches": [], "checked": [],
    "timeline": [], "logged_in": False, "ai_status": "Not checked",
}
for key, value in defaults.items():
    if key not in st.session_state:
        st.session_state[key] = value


def now():
    return datetime.now().strftime("%d-%m-%Y %H:%M:%S")


def add_event(text):
    st.session_state.timeline.append(now() + " — " + text)


def mask(detail):
    if len(detail) <= 4:
        return "****"
    return detail[:2] + "****" + detail[-2:]


def extract_details(messages):
    text = " ".join(messages)
    found = []
    patterns = [
        r"[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Za-z]{2,}",  # Email
        r"[A-Za-z0-9._-]{2,}@[A-Za-z]{2,}",                  # UPI / Telegram style
        r"@[A-Za-z0-9_]{3,}",                                 # Telegram
        r"\b[6-9]\d{9}\b",                                    # Indian phone
        r"\b\d{11,18}\b",                                     # Bank account
        r"\b[A-Z]{4}0[A-Z0-9]{6}\b",                          # IFSC
    ]
    for pattern in patterns:
        for item in re.findall(pattern, text):
            item = item.strip(",.")
            if item not in found:
                found.append(item)
    return found


def detect_scam(messages):
    text = " ".join(messages).lower()
    rules = [
        ("Fake Loan", ["loan", "கடன்", "kadan"]),
        ("OTP / Bank Fraud", ["otp", "kyc", "bank", "வங்கி", "account block"]),
        ("Fake Investment", ["invest", "crypto", "trading", "முதலீடு", "profit"]),
        ("Courier Fraud", ["parcel", "courier", "customs", "பார்சல்"]),
        ("Fake Part-Time Job", ["job", "வேலை", "velai", "salary", "earn"]),
    ]
    for name, words in rules:
        if any(word in text for word in words):
            return name
    return "-"


def risk_score(messages, extracted, matches):
    text = " ".join(messages).lower()
    score = 0
    for word in ["otp", "fee", "pay", "urgent", "block", "kyc", "password"]:
        if word in text:
            score += 15
    score += min(len(extracted) * 10, 30)
    if matches:
        score += 25
    score = min(score, 100)
    level = "High" if score >= 70 else "Medium" if score >= 40 else "Low"
    return score, level


def make_pdf(lines):
    safe = []
    for line in lines:
        clean = line.encode("latin-1", "ignore").decode("latin-1")
        clean = clean.replace("\\", "\\\\").replace("(", "\\(").replace(")", "\\)")
        safe.append(clean[:95])
    content = "BT /F1 12 Tf 50 800 Td "
    for i, line in enumerate(safe[:45]):
        if i:
            content += "0 -18 Td "
        content += "(" + line + ") Tj "
    content += "ET"
    stream = content.encode("latin-1")
    objects = [
        b"<< /Type /Catalog /Pages 2 0 R >>",
        b"<< /Type /Pages /Kids [3 0 R] /Count 1 >>",
        b"<< /Type /Page /Parent 2 0 R /MediaBox [0 0 595 842] "
        b"/Contents 4 0 R /Resources << /Font << /F1 5 0 R >> >> >>",
        b"<< /Length " + str(len(stream)).encode() + b" >>\nstream\n" + stream + b"\nendstream",
        b"<< /Type /Font /Subtype /Type1 /BaseFont /Helvetica >>",
    ]
    pdf = b"%PDF-1.4\n"
    offsets = []
    for i, obj in enumerate(objects, 1):
        offsets.append(len(pdf))
        pdf += str(i).encode() + b" 0 obj\n" + obj + b"\nendobj\n"
    xref = len(pdf)
    pdf += b"xref\n0 6\n0000000000 65535 f \n"
    for off in offsets:
        pdf += ("%010d 00000 n \n" % off).encode()
    pdf += b"trailer << /Size 6 /Root 1 0 R >>\nstartxref\n"
    pdf += str(xref).encode() + b"\n%%EOF"
    return pdf


# ---------- Sidebar / Login ----------
with st.sidebar:
    st.title("🛡️ NETRA AI")
    if not st.session_state.logged_in:
        st.subheader("Officer Login (Demo)")
        user = st.text_input("Username")
        password = st.text_input("Password", type="password")
        if st.button("Login"):
            if user == "officer" and password == "netra123":
                st.session_state.logged_in = True
                add_event("Officer logged in")
                st.rerun()
            else:
                st.error("Wrong demo login")
        st.caption("Demo login: officer / netra123")
    else:
        st.success("Officer logged in")
        if st.button("Logout"):
            st.session_state.logged_in = False
            st.rerun()

    page = st.radio("Navigation", [
        "Dashboard", "AI Honeypot Chat Simulator", "Scam Detection",
        "AI Risk Score", "Smart Link Analysis", "Evidence Timeline",
        "Case Database", "Investigation Reports", "Security & Privacy",
    ])
    demo_mode = st.toggle("Demo Mode", value=True)
    hide_details = st.toggle("Mask Personal Details", value=False)

if not st.session_state.logged_in:
    st.warning("Please login from the sidebar to continue.")
    st.stop()

# ---------- Officer + Chat ----------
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
            add_event("Officer stopped chat")
        if st.button("🔄 Start Again"):
            st.session_state.stopped = False
            st.session_state.messages = []
            st.session_state.matches = []
            st.session_state.checked = []
            add_event("New case started")
        if st.button("🤖 Check Gemini AI"):
            try:
                result = client.interactions.create(
                    model="gemini-3.5-flash-lite", input="Reply only: OK")
                st.session_state.ai_status = "Working: " + result.output_text.strip()
            except Exception as error:
                st.session_state.ai_status = "Not working: " + str(error)[:120]
        st.write("Gemini AI:", st.session_state.ai_status)
        if not approved:
            st.warning("Chat will start after officer approval")
        if st.session_state.stopped:
            st.error("Chat stopped by officer")

with right:
    with st.container(border=True):
        st.subheader("💬 AI Honeypot Chat Simulator")
        if demo_mode and st.button("▶️ Load Demo Scam Message"):
            st.session_state.messages.append(
                "Scammer: Part time job venuma? First fee 499 UPI la anupu. "
                "Indha UPI ku anupu quickjob@okaxis. En number 9876543210. "
                "Telegram @quickjob_support. Email quickjob@gmail.com")
            add_event("Demo scam message loaded")
        with st.form("chat_form", clear_on_submit=True):
            scammer_message = st.text_input("Enter scammer message")
            send = st.form_submit_button("Send ➤")
        if send and approved and not st.session_state.stopped:
            st.session_state.messages.append("Scammer: " + scammer_message)
            add_event("Scammer message received")
            history = chr(10).join(st.session_state.messages)
            prompt = (
                "You are a fake " + persona + " persona in a police honeypot demo. "
                "Reply in the same language as the scammer: Tamil, English or Tanglish. "
                "Keep it short and natural. Ask questions so the scammer reveals "
                "UPI, phone, Telegram or bank details. Never pay money, never share "
                "OTP or password, never say you are AI or police. One short reply only. "
                + history + " Persona:"
            )
            try:
                result = client.interactions.create(
                    model="gemini-3.5-flash-lite", input=prompt)
                reply = result.output_text.strip()
                st.session_state.ai_status = "Working"
            except Exception:
                reply = "Okay, what should I do next?"
                st.session_state.ai_status = "Fallback reply used"
            st.session_state.messages.append("Persona: " + reply)
            add_event("AI persona replied")
        for message in st.session_state.messages:
            if message.startswith("Scammer:"):
                st.error("🦹 " + message)
            else:
                st.success("🤖 " + message)

# ---------- Detection / Database ----------
scam_type = detect_scam(st.session_state.messages)
extracted = extract_details(st.session_state.messages)

for detail in extracted:
    if detail not in st.session_state.checked:
        found = db.execute(
            "SELECT detail FROM cases WHERE detail = ?", (detail,)).fetchone()
        if found and detail not in st.session_state.matches:
            st.session_state.matches.append(detail)
            add_event("Duplicate alert: " + detail)
        db.execute("INSERT OR IGNORE INTO cases VALUES (?, ?)", (detail, scam_type))
        db.commit()
        st.session_state.checked.append(detail)
        add_event("Detail saved to database: " + detail)

score, level = risk_score(st.session_state.messages, extracted, st.session_state.matches)
rows = db.execute("SELECT detail, scam_type FROM cases").fetchall()
type_counts = Counter(saved_type for _, saved_type in rows)

summary = (
    "Scam type: " + scam_type + ". Details found: " + str(len(extracted)) +
    ". Duplicate matches: " + str(len(st.session_state.matches)) +
    ". Risk: " + level + " (" + str(score) + "/100). "
    "Officer verification is mandatory before action."
)

# ---------- Analytics ----------
st.subheader("📊 Analytics Dashboard")
a, b, c, d = st.columns(4)
a.metric("Total Saved Details", len(rows))
b.metric("Scam Types", len([t for t in type_counts if t != "-"]))
c.metric("Duplicate Alerts", len(st.session_state.matches))
d.metric("AI Risk Score", str(score) + " / 100", level)

col1, col2, col3 = st.columns(3)

with col1:
    with st.container(border=True):
        st.subheader("🔎 Scam Detection")
        st.write("Detected Scam:", scam_type)
        for detail in extracted:
            st.write("📌", mask(detail) if hide_details else detail)
            if detail in st.session_state.matches:
                st.warning("🚨 Duplicate Alert: already reported!")
            else:
                st.success("✅ New detail saved to database")

with col2:
    with st.container(border=True):
        st.subheader("🕸️ Smart Link Analysis")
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
            label = mask(detail) if hide_details else detail
            graph += 'Suspect -> "' + label + '"; '
            if detail in st.session_state.matches:
                graph += '"' + label + '" -> "Old Case"; '
        graph += "}"
        st.graphviz_chart(graph)

with col3:
    with st.container(border=True):
        st.subheader("👤 Suspect Profile")
        st.metric("Scam Type", scam_type)
        st.metric("Risk Level", level, str(score) + "/100")
        st.write("Persona:", persona)
        st.write("🧠 AI Scam Summary")
        st.write(summary)

# ---------- Timeline ----------
with st.container(border=True):
    st.subheader("🕒 Evidence Timeline")
    if st.session_state.timeline:
        for event in st.session_state.timeline:
            st.write("•", event)
    else:
        st.write("No events yet.")

# ---------- Database ----------
with st.container(border=True):
    st.subheader("🗄️ Case Database")
    for detail, saved_type in rows:
        col_a, col_b = st.columns([4, 1])
        shown = mask(detail) if hide_details else detail
        col_a.write("💾 " + shown + " | " + saved_type)
        if col_b.button("🗑️ Delete", key="delete_" + detail):
            db.execute("DELETE FROM cases WHERE detail = ?", (detail,))
            db.commit()
            add_event("Database detail deleted: " + detail)
            st.rerun()

# ---------- Reports ----------
report_lines = [
    "NETRA AI Investigation Report",
    "Generated: " + now(),
    "Team: Team Aran",
    "Persona: " + persona,
    "Scam Type: " + scam_type,
    "Risk Score: " + str(score) + "/100 (" + level + ")",
    "Summary: " + summary,
    "",
    "Extracted Details:",
] + ["- " + detail for detail in extracted] + [
    "",
    "Duplicate Matches:",
] + ["- " + detail for detail in st.session_state.matches] + [
    "",
    "Chat Transcript:",
] + st.session_state.messages + [
    "",
    "Evidence Timeline:",
] + st.session_state.timeline + [
    "",
    "Safety Note: AI result is not final proof. Officer verification is mandatory.",
]
report_text = chr(10).join(report_lines)

with st.container(border=True):
    st.subheader("📄 Investigation Reports")
    st.download_button("Download Text Report", report_text, "netra-report.txt")
    st.download_button("Download PDF Report", make_pdf(report_lines),
                       "netra-report.pdf", mime="application/pdf")

# ---------- Security ----------
with st.container(border=True):
    st.subheader("🔐 Security & Privacy")
    st.write("• Demo mode uses fake sample scam messages.")
    st.write("• Officer login and approval are mandatory.")
    st.write("• Personal details can be masked from the sidebar.")
    st.write("• Never collect OTP, passwords, or bank credentials.")
    st.write("• AI result is not final proof; officer verification is mandatory.")
    st.write("• Current page:", page)
