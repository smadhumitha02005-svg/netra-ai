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
if "page" not in st.session_state:
    st.session_state.page = 1
if "officer_approved" not in st.session_state:
    st.session_state.officer_approved = False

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

    rows = db.execute("SELECT detail, scam_type FROM cases").fetchall()
    type_counts = Counter(saved_type for _, saved_type in rows)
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
                st.bar_chart({"Number of Case Details": dict(type_counts)})
            else:
                st.write("No saved case details yet.")
            for saved_type, count in type_counts.most_common():
                percent = round(count * 100 / len(rows)) if rows else 0
                st.write("• " + saved_type + ": " + str(count)
                         + " case details (" + str(percent) + "%)")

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
        csv_lines = ["detail,scam_type"]
        for detail, saved_type in rows:
            shown = detail[:2] + "****" + detail[-2:] if mask_details and len(detail) > 4 else detail
            csv_lines.append(shown + "," + saved_type)
            col_a, col_b = st.columns([4, 1])
            col_a.write("💾 " + shown + " | " + saved_type)
            if col_b.button("🗑️ Delete", key="delete_" + detail):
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
        found = db.execute(
            "SELECT detail FROM cases WHERE detail = ?", (detail,)).fetchone()
        if found:
            st.session_state.matches.append(detail)
        db.execute("INSERT OR IGNORE INTO cases VALUES (?, ?)",
                   (detail, scam_type))
        db.commit()
        st.session_state.checked.append(detail)

risk_score = min(100, len(extracted) * 15 + len(st.session_state.matches) * 25
                 + sum(15 for word in ["otp", "fee", "urgent", "block", "kyc"]
                       if word in all_text))
risk_level = "High" if risk_score >= 70 else "Medium" if risk_score >= 40 else "Low"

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
        st.write("Persona:", persona)
        now = datetime.now(ZoneInfo("Asia/Kolkata")).strftime("%d %b %Y, %I:%M %p IST")
        report_lines = [
            "Netra AI Report", "Generated: " + now, "Persona: " + persona,
            "Scam Type: " + scam_type,
            "Risk Score: " + str(risk_score) + "/100 (" + risk_level + ")",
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

with st.container(border=True):
    st.subheader("📊 Analytics & Database")
    st.write("Click Next in Officer Control to view case counts, graphs and the secure database.")
