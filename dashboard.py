import streamlit as st
from google import genai

st.title("Netra AI")
st.write("Police Honeypot Dashboard")

client = genai.Client(api_key=st.secrets["GEMINI_API_KEY"])

if "messages" not in st.session_state:
    st.session_state.messages = []
if "stopped" not in st.session_state:
    st.session_state.stopped = False

persona = st.selectbox("Persona select pannu", [
    "Student - Part Time Job",
    "Loan Applicant",
    "Bank Customer",
    "Investor",
    "Parcel Receiver",
])
approved = st.checkbox("Officer Approve")
if st.button("Stop Chat"):
    st.session_state.stopped = True
if st.button("Start Again"):
    st.session_state.stopped = False
    st.session_state.messages = []

if not approved:
    st.warning("Officer approve panna apram dhaan chat start aagum")
if st.session_state.stopped:
    st.error("Chat stopped by officer")

with st.form("chat_form", clear_on_submit=True):
    scammer_message = st.text_input("Scammer message type pannu")
    send = st.form_submit_button("Send")

if send and approved and not st.session_state.stopped:
    st.session_state.messages.append("Scammer: " + scammer_message)
    history = "\n".join(st.session_state.messages)
    prompt = (
        "You are a fake " + persona + " persona in a police honeypot demo. "
        "Reply in short simple Tanglish like a normal person. "
        "Ask natural questions so the scammer reveals UPI, phone, "
        "Telegram or bank details. Never pay money, never share OTP, "
        "never say you are AI or police. One short reply only.\n\n"
        + history + "\nPersona:"
    )
    try:
        result = client.interactions.create(
            model="gemini-3.5-flash-lite", input=prompt
        )
        reply = result.output_text.strip()
    except Exception:
        reply = "Seri anna, apram enna pannanum?"
    st.session_state.messages.append("Persona: " + reply)

old_cases = ["quickjob@okaxis"]
extracted = []

st.header("Live Chat")
for message in st.session_state.messages:
    st.write(message)
    for word in message.split():
        if "@" in word and word not in extracted:
            extracted.append(word)
        if word.isdigit() and len(word) == 10 and word not in extracted:
            extracted.append(word)

st.header("Extracted Details")
for detail in extracted:
    st.write("-", detail)
    if detail in old_cases:
        st.warning("MATCH: " + detail + " pazhaya case-la irukku!")

st.header("Link Graph")
graph = "digraph { Suspect"
for detail in extracted:
    graph += ' -> "' + detail + '"'
    if detail in old_cases:
        graph += ' "' + detail + '" -> "Old Case"'
graph += " }"
st.graphviz_chart(graph)

st.header("Suspect Profile")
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
    scam_type = "Innum theriyala"
st.write("Scam Type:", scam_type)
st.write("Persona:", persona)

report = "Netra AI Report\nScam Type: " + scam_type + "\n" + "\n".join(extracted)
st.download_button("Download Report", report, "report.txt")