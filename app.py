import os
import smtplib
from datetime import datetime
from email.mime.multipart import MIMEMultipart
from email.mime.text import MIMEText
from pathlib import Path

import pandas as pd
import streamlit as st
from dotenv import load_dotenv
from langchain_core.messages import HumanMessage, SystemMessage
from langchain_ollama import ChatOllama

load_dotenv()

SAMPLE_CATALOGUE = Path("Product Details.xlsx")
INQUIRY_LOG_FILE = Path("customer_inquiries.xlsx")


def create_sample_catalogue() -> Path:
    """Generate a sample 'Product Details.xlsx' file for quick testing."""
    df = pd.DataFrame(
        [
            {
                "Product_ID": "P-101",
                "Product_Name": "AeroRun Nitro Cushion Shoes",
                "Category": "Footwear",
                "Price_INR": 8999,
                "Stock_Status": "In Stock",
                "Warranty": "1 Year",
                "Description": "High-stack nitrogen foam running shoes with breathable mesh upper",
            },
            {
                "Product_ID": "P-102",
                "Product_Name": "ThermoSteel Vacuum Flask 1L",
                "Category": "Accessories",
                "Price_INR": 1499,
                "Stock_Status": "In Stock",
                "Warranty": "2 Years",
                "Description": "Double-wall 316 stainless steel insulated bottle, 24h cold retention",
            },
            {
                "Product_ID": "P-103",
                "Product_Name": "PulseTrack Dual-GPS Watch",
                "Category": "Wearables",
                "Price_INR": 13999,
                "Stock_Status": "Low Stock",
                "Warranty": "1 Year",
                "Description": "Multi-band GPS sports watch with heart-rate sensor and 14-day battery",
            },
            {
                "Product_ID": "P-104",
                "Product_Name": "PureAir HEPA-13 Room Purifier",
                "Category": "Home Appliances",
                "Price_INR": 6999,
                "Stock_Status": "Out of Stock",
                "Warranty": "2 Years",
                "Description": "True HEPA-13 air purifier with PM2.5 display and whisper sleep mode",
            },
        ]
    )
    df.to_excel(SAMPLE_CATALOGUE, index=False)
    return SAMPLE_CATALOGUE


def log_inquiry(
    customer_name: str,
    customer_email: str,
    query: str,
    ai_response: str,
    action_taken: str,
    email_status: str,
) -> None:
    new_row = pd.DataFrame(
        [
            {
                "Timestamp": datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
                "Customer_Name": customer_name,
                "Customer_Email": customer_email,
                "Query": query,
                "AI_Response": ai_response,
                "Action_Taken": action_taken,
                "Email_Status": email_status,
            }
        ]
    )
    if INQUIRY_LOG_FILE.exists():
        existing_df = pd.read_excel(INQUIRY_LOG_FILE)
        updated_df = pd.concat([existing_df, new_row], ignore_index=True)
    else:
        updated_df = new_row
    updated_df.to_excel(INQUIRY_LOG_FILE, index=False)


def send_brevo_email(to_email: str, subject: str, body: str) -> tuple[bool, str]:
    smtp_server = os.getenv("BREVO_SMTP_SERVER", "smtp-relay.brevo.com")
    smtp_port = int(os.getenv("BREVO_SMTP_PORT", "587"))
    smtp_login = os.getenv("BREVO_SMTP_LOGIN", "")
    smtp_key = os.getenv("BREVO_SMTP_KEY", "")
    sender_email = os.getenv("SENDER_EMAIL", "")

    if not all([smtp_login, smtp_key, sender_email, to_email]):
        return False, "Missing Brevo SMTP credentials or recipient email in .env."

    msg = MIMEMultipart()
    msg["From"] = sender_email
    msg["To"] = to_email
    msg["Subject"] = subject
    msg.attach(MIMEText(body, "plain"))

    try:
        with smtplib.SMTP(smtp_server, smtp_port, timeout=15) as server:
            server.ehlo()
            server.starttls()
            server.ehlo()
            server.login(smtp_login, smtp_key)
            server.sendmail(sender_email, [to_email], msg.as_string())
        return True, f"Sent to {to_email}"
    except Exception as exc:
        return False, f"SMTP Error: {exc}"


# --- Page Setup ---
st.set_page_config(page_title="Product Catalogue Assistant", page_icon="📦", layout="centered")
st.title("Product Catalogue Assistant")

# --- Sidebar Controls ---
with st.sidebar:
    st.header("Ollama & Email Settings")
    selected_model = st.selectbox(
        "Local Ollama Model",
        options=[
            "llama3.2:latest",
            "qwen2.5:latest",
            "llama3.1:8b",
            "qwen2.5:1.5b",
            "gemma3:4b",
        ],
        index=0,
    )
    st.divider()
    customer_name = st.text_input("Customer Name", value="Demo Customer")
    customer_email = st.text_input("Customer Email", placeholder="customer@example.com")
    email_customer = st.checkbox("Email reply to customer", value=False)
    escalate_rm = st.checkbox("Escalate / notify RM via email", value=False)

# --- Excel Upload Gate (matches instructor's UI) ---
uploaded_file = st.file_uploader(
    "Upload the product catalogue ('Product Details.xlsx' Excel file)",
    type=["xlsx"],
)

col1, col2 = st.columns([1, 2])
with col1:
    if st.button("Create Sample Excel"):
        path = create_sample_catalogue()
        st.success(f"Created `{path.name}` in project folder.")

df_catalogue = None
if uploaded_file is not None:
    df_catalogue = pd.read_excel(uploaded_file)
elif SAMPLE_CATALOGUE.exists():
    with col2:
        if st.checkbox(f"Load local `{SAMPLE_CATALOGUE.name}`", value=False):
            df_catalogue = pd.read_excel(SAMPLE_CATALOGUE)

if df_catalogue is None:
    st.info("Please upload a product catalogue Excel file to start chatting.")
    st.stop()

with st.expander("Preview Product Catalogue", expanded=False):
    st.dataframe(df_catalogue)

# --- Chat History ---
if "messages" not in st.session_state:
    st.session_state.messages = []

for message in st.session_state.messages:
    with st.chat_message(message["role"]):
        st.markdown(message["content"])

# --- Chat Input & Local Ollama Inference ---
user_query = st.chat_input("Ask about products, pricing, stock, or request RM follow-up...")

if user_query:
    st.session_state.messages.append({"role": "user", "content": user_query})
    with st.chat_message("user"):
        st.markdown(user_query)

    catalogue_csv = df_catalogue.to_csv(index=False)
    system_prompt = (
        "You are a helpful Product Catalogue Assistant. "
        "Answer customer questions strictly using the product catalogue below. "
        "Do not invent products or prices not listed in the table. "
        "If an item is out of stock, or if the customer asks for bulk orders, discounts, "
        "or human assistance, mention that their request can be escalated to a Relationship Manager (RM).\n\n"
        f"PRODUCT CATALOGUE:\n{catalogue_csv}"
    )

    with st.chat_message("assistant"):
        with st.spinner(f"Thinking with {selected_model}..."):
            llm = ChatOllama(model=selected_model, temperature=0.2)
            response = llm.invoke(
                [
                    SystemMessage(content=system_prompt),
                    HumanMessage(content=user_query),
                ]
            )
            reply_text = (
                response.content
                if isinstance(response.content, str)
                else str(response.content)
            )
            st.markdown(reply_text)

            statuses = []
            actions = ["Answered Query"]

            if email_customer:
                if customer_email.strip():
                    _, msg = send_brevo_email(
                        to_email=customer_email.strip(),
                        subject=f"Product Catalogue Support - {customer_name or 'Customer'}",
                        body=(
                            f"Hi {customer_name or 'there'},\n\n"
                            f"Your question: \"{user_query}\"\n\n"
                            f"Response:\n{reply_text}\n\n"
                            "Regards,\nProduct Support Team"
                        ),
                    )
                    statuses.append(f"Customer Email: {msg}")
                    actions.append("Emailed Customer")
                else:
                    statuses.append("Customer Email: Skipped (enter Customer Email in sidebar)")

            if escalate_rm:
                rm_email = os.getenv("RM_EMAIL", "").strip()
                _, msg = send_brevo_email(
                    to_email=rm_email,
                    subject=f"[RM Escalation] Inquiry from {customer_name or 'Customer'}",
                    body=(
                        f"Customer Name: {customer_name}\n"
                        f"Customer Email: {customer_email or 'Not provided'}\n"
                        f"Customer Query: {user_query}\n\n"
                        f"Assistant Reply:\n{reply_text}"
                    ),
                )
                statuses.append(f"RM Alert: {msg}")
                actions.append("Escalated to RM")

            email_status_str = " | ".join(statuses) if statuses else "No email sent"
            if statuses:
                st.info(email_status_str)

            log_inquiry(
                customer_name=customer_name or "Anonymous",
                customer_email=customer_email or "N/A",
                query=user_query,
                ai_response=reply_text,
                action_taken=", ".join(actions),
                email_status=email_status_str,
            )

    st.session_state.messages.append({"role": "assistant", "content": reply_text})

if INQUIRY_LOG_FILE.exists():
    with st.expander("View Logged Inquiries (customer_inquiries.xlsx)", expanded=False):
        st.dataframe(pd.read_excel(INQUIRY_LOG_FILE))
