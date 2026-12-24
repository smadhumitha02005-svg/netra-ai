import re
import sqlite3
from collections import Counter
from datetime import datetime
from zoneinfo import ZoneInfo
import streamlit as st
from google import genai

st.set_page_config(page_title="Netra AI", page_icon="🛡️", layout="wide")

st.markdown("""
<style>
@import url('https://fonts.googleapis.com/css2?family=Manrope:wght@400;600;700;800&display=swap');
* { font-family: 'Manrope', sans-serif !important; }
.stApp { background: #070b1d; }
.block-container { max-width: 1450px; padding-top: 1.2rem; }
header[data-testid='stHeader'] { background: transparent !important; }
h2, h3 { color: #ffffff !important; font-weight: 800 !important; letter-spacing: .2px; }
p, label, span, li { color: #e5e7eb !important; font-size: 15px; }
div[data-testid="stVerticalBlockBorderWrapper"] {
    background: linear-gradient(160deg, #111735, #0d1430);
    border: 1px solid #2b3566;
    border-radius: 18px;
    padding: 18px;
    box-shadow: 0 10px 28px rgba(0,0,0,.28);
}
div[data-testid="stVerticalBlockBorderWrapper"] h2,
div[data-testid="stVerticalBlockBorderWrapper"] h3,
div[data-testid="stVerticalBlockBorderWrapper"] p,
div[data-testid="stVerticalBlockBorderWrapper"] label,
div[data-testid="stVerticalBlockBorderWrapper"] span,
div[data-testid="stVerticalBlockBorderWrapper"] li { color: #f8fafc !important; }
section[data-testid="stSidebar"] { background: #0a1029 !important; border-right: 1px solid #232b55; }
section[data-testid="stSidebar"] h2,
section[data-testid="stSidebar"] h3,
section[data-testid="stSidebar"] p,
section[data-testid="stSidebar"] label,
section[data-testid="stSidebar"] span { color: #ffffff !important; }
input, textarea { color: #111827 !important; background: #ffffff !important; border-radius: 10px !important; }
div[data-baseweb="select"] > div { background: #ffffff !important; color: #111827 !important; border-radius: 10px !important; }
button {
    background: linear-gradient(90deg, #7c3aed, #8b5cf6) !important;
    color: #ffffff !important;
    border: 0 !important;
    border-radius: 11px !important;
    font-weight: 700 !important;
    transition: transform .18s ease, filter .18s ease;
}
button:hover { transform: translateY(-1px); filter: brightness(1.08); }
button p, button span { color: #ffffff !important; }
div[data-testid="stAlert"] { border-radius: 12px; }
div[data-testid="stAlert"] p { color: #111827 !important; }
div[data-testid="stMetricValue"] { color: #a78bfa !important; font-weight: 800 !important; }
.hero {
    background: linear-gradient(120deg, #17113d, #24135f 55%, #111735);
    border: 1px solid #3b2f7a;
    border-radius: 20px;
    padding: 26px 30px;
    margin-bottom: 18px;
}
.hero h1 { color: #ffffff !important; font-size: 42px; margin: 0; }
.hero h1 span { color: #a78bfa; }
.hero p { color: #cbd5e1 !important; font-size: 17px; margin: 6px 0 0; }
.hero .tag { color: #ddd6fe !important; font-weight: 700; }
</style>
<div class="hero">
    <h1>Welcome to <span>Netra AI</span></h1>
    <p>Your AI-powered partner in cyber safety</p>
    <p class="tag">Detect • Analyze • Protect &nbsp; | &nbsp; Stop Scams. Secure Tomorrow.</p>
</div>
""", unsafe_allow_html=True)

db = sqlite3.connect("netra.db", check_same_thread=False)
db.execute("CREATE TABLE IF NOT EXISTS cases (detail TEXT PRIMARY KEY, scam_type TEXT)")
columns = [row[1] for row in db.execute("PRAGMA table_info(cases)")]
if "status" not in columns:
    db.execute("ALTER TABLE cases ADD COLUMN status TEXT DEFAULT 'Investigating'")
db.execute("INSERT OR IGNORE INTO cases (detail, scam_type, status) VALUES (?, ?, ?)",
           ("quickjob@okaxis", "Fake Part-Time Job", "Investigating"))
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
if "page" not in st.session_state:
    st.session_state.page = 1
if "officer_approved" not in st.session_state:
    st.session_state.officer_approved = False
if "audit_logs" not in st.session_state:
    st.session_state.audit_logs = []

def check_old_case(detail):
    # Demo mode: check the local SQLite database.
    # Future: with official permission, replace this local check
    # with a secure police database API call.
    found = db.execute(
        "SELECT detail FROM cases WHERE detail = ?", (detail,)).fetchone()
    return found is not None


def add_audit(event):
    time_now = datetime.now(ZoneInfo("Asia/Kolkata")).strftime("%d %b %Y, %I:%M:%S %p IST")
    st.session_state.audit_logs.append(time_now + " - " + event)

with st.sidebar:
    st.subheader("🛡️ Netra AI")
    st.write("Detect • Analyze • Protect")
    theme = st.radio("Theme", ["Dark", "Light"], horizontal=True)
    if st.session_state.officer_approved:
        if st.button("📊 Dashboard", key="side_dashboard"):
            st.session_state.page = 2
            st.rerun()
        if st.button("📈 Analytics & Database", key="side_analytics"):
            st.session_state.page = 3
            st.rerun()
    st.write("Stay Safe Online")
    st.caption("Think. Verify. Report.")

if theme == "Light":
    st.markdown("""
    <style>
    .stApp { background: linear-gradient(135deg, #e0f2fe, #f8fafc) !important; }
    h2, h3, p, label, span { color: #0f172a !important; }
    .hero { background: linear-gradient(120deg, #ede9fe, #e0f2fe); border-color: #c4b5fd; }
    .hero h1 { color: #0f172a !important; text-shadow: none; }
    .hero p, .hero .tag { color: #334155 !important; }
    div[data-testid="stVerticalBlockBorderWrapper"] {
        background: #ffffff !important; border-color: #dbeafe;
        box-shadow: 0 8px 24px rgba(15,23,42,.08);
    }
    div[data-testid="stVerticalBlockBorderWrapper"] h2,
    div[data-testid="stVerticalBlockBorderWrapper"] h3,
    div[data-testid="stVerticalBlockBorderWrapper"] p,
    div[data-testid="stVerticalBlockBorderWrapper"] label,
    div[data-testid="stVerticalBlockBorderWrapper"] span,
    div[data-testid="stVerticalBlockBorderWrapper"] li { color: #0f172a !important; }
    section[data-testid="stSidebar"] { background: #ffffff !important; }
    section[data-testid="stSidebar"] h2,
    section[data-testid="stSidebar"] h3,
    section[data-testid="stSidebar"] p,
    section[data-testid="stSidebar"] label,
    section[data-testid="stSidebar"] span { color: #0f172a !important; }
    </style>
    """, unsafe_allow_html=True)

# Page 1: Officer security approval
if st.session_state.page == 1:
    _, center, _ = st.columns([1, 1.2, 1])
    with center:
        with st.container(border=True):
            st.subheader("🔐 Officer Approval")
            st.write("Enter the security password to continue.")
            with st.form("officer_login"):
                username = st.text_input("Officer Username")
                password = st.text_input("Security Password", type="password")
                approve = st.checkbox("Officer Approve")
                next_page = st.form_submit_button("Next Page ➤")
            if next_page:
                if username == "officer" and password == "netra123" and approve:
                    st.session_state.officer_approved = True
                    add_audit("Officer approved and logged in")
                    st.session_state.page = 2
                    st.rerun()
                elif not approve:
                    st.error("Please tick Officer Approve.")
                else:
                    st.error("Username or password wrong.")
            st.caption("Demo login: officer / netra123")
    st.stop()

# Page 3: Analytics, database and security
if st.session_state.page == 3:
    st.subheader("📊 Analytics Dashboard")
    nav1, nav2 = st.columns(2)
    if nav1.button("⬅️ Back to Project Page"):
        st.session_state.page = 2
        st.rerun()
    if nav2.button("🔐 Back to Approval Page"):
        st.session_state.page = 1
        st.session_state.officer_approved = False
        st.rerun()

    rows = db.execute("SELECT detail, scam_type, status FROM cases").fetchall()
    type_counts = Counter(saved_type for _, saved_type, _ in rows)
    m1, m2, m3, m4 = st.columns(4)
    m1.metric("Total Saved Case Details", len(rows))
    m2.metric("Scam Types", len([name for name in type_counts if name != "-"]))
    m3.metric("Duplicate Alerts", len(st.session_state.matches))
    m4.metric("Chat Messages", len(st.session_state.messages))

    chart_col, security_col = st.columns(2)
    with chart_col:
        with st.container(border=True):
            st.subheader("📈 Cases by Scam Type")
            st.write("This graph shows how many saved case details belong to each scam type.")
            st.write("Example: Fake Loan = 3 means 3 saved details are linked to loan scams.")
            if type_counts:
                max_count = max(type_counts.values())
                for saved_type, count in type_counts.most_common():
                    percent = round(count * 100 / len(rows)) if rows else 0
                    width = round(count * 100 / max_count)
                    st.markdown(
                        "<div style='margin:14px 0'>"
                        "<div style='display:flex;justify-content:space-between'>"
                        "<b>" + saved_type + "</b><span>" + str(count)
                        + " case details (" + str(percent) + "%)</span></div>"
                        "<div style='height:18px;background:#232b55;border-radius:99px;overflow:hidden;margin-top:6px'>"
                        "<div style='height:100%;width:" + str(width)
                        + "%;background:linear-gradient(90deg,#7c3aed,#22d3ee);border-radius:99px'></div>"
                        "</div></div>", unsafe_allow_html=True)
            else:
                st.write("No saved case details yet.")

    with security_col:
        with st.container(border=True):
            st.subheader("🔐 Database Security")
            st.write("Purpose: protect saved case details and show judges how the database is kept safe.")
            st.write("• Officer password approval is required.")
            st.write("• Personal details are masked by default.")
            st.write("• API key is kept in Streamlit Secrets, not GitHub.")
            st.write("• Demo uses fake details only.")
            st.write("• Officer can delete saved details.")
            st.write("• Real police database needs official permission.")

    with st.container(border=True):
        st.subheader("🗄️ Case Database")
        mask_details = st.toggle("Mask Personal Details", value=True)
        csv_lines = ["detail,scam_type,status"]
        for detail, saved_type, status in rows:
            shown = detail[:2] + "****" + detail[-2:] if mask_details and len(detail) > 4 else detail
            csv_lines.append(shown + "," + saved_type + "," + status)
            col_a, col_b = st.columns([4, 1])
            col_a.write("💾 " + shown + " | " + saved_type + " | Status: " + status)
            if col_b.button("🗑️ Delete", key="delete_" + detail):
                add_audit("Officer deleted a saved case detail")
                db.execute("DELETE FROM cases WHERE detail = ?", (detail,))
                db.commit()
                st.rerun()
        st.download_button("Download Database CSV", chr(10).join(csv_lines),
                           "netra-database.csv", mime="text/csv")
    st.stop()

# Page 2: Netra AI project dashboard
left, right = st.columns([1, 2])

with left:
    with st.container(border=True):
        st.subheader("👮 Officer Control")
        persona = st.selectbox("Select Persona", [
            "Student - Part Time Job", "Loan Applicant", "Bank Customer",
            "Investor", "Parcel Receiver", "Senior Citizen", "Job Seeker",
            "Online Seller", "Farmer", "Homemaker", "Crypto Trader",
            "College Student",
        ], key="persona")
        approved = st.session_state.officer_approved
        st.success("✅ Officer Approved")
        if st.button("⬅️ Back to Approval Page"):
            st.session_state.page = 1
            st.session_state.officer_approved = False
            st.rerun()
        if st.button("📊 Next: Analytics & Database ➤"):
            st.session_state.page = 3
            st.rerun()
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
        st.info("Demo only: use fake details. Never enter real OTP, PIN, password or CVV.")
        with st.form("chat_form", clear_on_submit=True):
            scammer_message = st.text_input("Enter scammer message")
            send = st.form_submit_button("Send ➤")
        secret_pattern = (
            r"\b(otp|pin|cvv)\b\s*[:=-]?\s*\d{3,8}\b"
            r"|\b(password|passwd|pwd)\b\s*[:=-]\s*\S+"
        )
        if send and re.search(secret_pattern, scammer_message.lower()):
            st.error("Safety block: do not enter a real OTP, PIN, password or CVV.")
        elif send and approved and not st.session_state.stopped:
            st.session_state.messages.append("Scammer: " + scammer_message)
            add_audit("Simulated scammer message received")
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
if "loan" in all_text or "கடன்" in all_text or "kadan" in all_text:
    scam_type = "Fake Loan"
elif "otp" in all_text or "kyc" in all_text or "bank" in all_text or "வங்கி" in all_text:
    scam_type = "OTP / Bank Fraud"
elif "invest" in all_text or "crypto" in all_text or "trading" in all_text or "முதலீடு" in all_text:
    scam_type = "Fake Investment"
elif "parcel" in all_text or "courier" in all_text or "customs" in all_text or "பார்சல்" in all_text:
    scam_type = "Courier Fraud"
elif "job" in all_text or "வேலை" in all_text or "velai" in all_text:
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
        if check_old_case(detail):
            st.session_state.matches.append(detail)
            add_audit("Duplicate scam alert generated")
        else:
            add_audit("New case detail saved to database")
        db.execute("INSERT OR IGNORE INTO cases (detail, scam_type, status) VALUES (?, ?, ?)",
                   (detail, scam_type, "Investigating"))
        db.commit()
        st.session_state.checked.append(detail)

risk_score = min(100, len(extracted) * 15 + len(st.session_state.matches) * 25
                 + sum(15 for word in ["otp", "fee", "urgent", "block", "kyc"]
                       if word in all_text))
risk_level = "High" if risk_score >= 70 else "Medium" if risk_score >= 40 else "Low"
reason_words = [word for word in ["job", "loan", "otp", "kyc", "bank", "invest",
                "crypto", "parcel", "courier", "fee", "urgent"] if word in all_text]
confidence = 0 if scam_type == "-" else min(96, 65 + len(reason_words) * 8)
risk_reasons = []
if "fee" in all_text:
    risk_reasons.append("Advance fee requested")
if "otp" in all_text or "kyc" in all_text:
    risk_reasons.append("OTP/KYC pressure detected")
if "urgent" in all_text or "block" in all_text:
    risk_reasons.append("Urgency or account-block threat detected")
if extracted:
    risk_reasons.append(str(len(extracted)) + " suspect detail(s) extracted")
if st.session_state.matches:
    risk_reasons.append("Duplicate detail matched an old case")
if not risk_reasons:
    risk_reasons.append("No strong risk signal yet")

col1, col2, col3 = st.columns(3)

with col1:
    with st.container(border=True):
        st.subheader("🔎 Extracted Details")
        for detail in extracted:
            st.write("📌", detail)
            if detail in st.session_state.matches:
                st.warning("🚨 Duplicate Alert: " + detail + " already in an old case!")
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
        st.metric("AI Risk Score", str(risk_score) + " / 100", risk_level)
        st.write("Classification Confidence:", str(confidence) + "%")
        st.write("Reason Words:", ", ".join(reason_words) if reason_words else "-")
        st.write("Risk Reasons:")
        for reason in risk_reasons:
            st.write("•", reason)
        st.write("Persona:", persona)
        now = datetime.now(ZoneInfo("Asia/Kolkata")).strftime("%d %b %Y, %I:%M %p IST")
        report_lines = [
            "Netra AI Report", "Generated: " + now, "Persona: " + persona,
            "Scam Type: " + scam_type,
            "Risk Score: " + str(risk_score) + "/100 (" + risk_level + ")",
            "Classification Confidence: " + str(confidence) + "%",
            "Risk Reasons: " + "; ".join(risk_reasons),
            "", "Extracted Details:",
        ] + ["- " + detail for detail in extracted] + [
            "", "Duplicate Matches:",
        ] + ["- " + detail for detail in st.session_state.matches] + [
            "", "Chat Transcript:",
        ] + st.session_state.messages + [
            "", "Safety: AI result is not final proof. Officer verification is mandatory.",
        ]
        report = chr(10).join(report_lines)
        st.download_button("📄 Download Report", report, "report.txt")

summary_col, timeline_col = st.columns(2)
with summary_col:
    with st.container(border=True):
        st.subheader("🧠 AI Investigation Summary")
        st.write("Persona", persona, "is investigating a", scam_type, "case.")
        st.write(len(extracted), "detail(s) extracted and",
                 len(st.session_state.matches), "duplicate alert(s) found.")
        st.write("Risk is", risk_level, "at", str(risk_score) + "/100.")
        st.write("Next action: officer verification and account blocking request.")
with timeline_col:
    with st.container(border=True):
        st.subheader("🕒 Evidence Timeline & Audit Logs")
        if st.session_state.audit_logs:
            for log in st.session_state.audit_logs:
                st.write("•", log)
        else:
            st.write("No evidence events yet.")

with st.container(border=True):
    st.subheader("📊 Analytics & Database")
    st.write("Click Next in Officer Control to view case counts, graphs and the secure database.")
