# Customer Support Escalation Agent

A Streamlit customer support assistant powered by local Ollama with Excel product catalogue lookup, inquiry logging, and SMTP email escalation. Answers common product queries and escalates unresolved tickets automatically.

> **Demo / Data Notice:** `Product Details.xlsx` contains a synthetic 4-row demo catalogue, and runtime logs such as `customer_inquiries.xlsx` are excluded via `.gitignore`. No real customer data or credentials are included.

## Tech Stack
- **UI:** Streamlit
- **LLM Runtime:** Local Ollama
- **Data / Escalation:** Excel (`openpyxl` / `pandas`), SMTP
- **Language:** Python

## Project Structure
```text
customer-support-escalation-agent/
├── .env.example
├── .gitignore
├── Product Details.xlsx
├── app.py
└── requirements.txt
```

## Quick Start
```bash
git clone https://github.com/dwivediishan457/customer-support-escalation-agent.git
cd customer-support-escalation-agent
pip install -r requirements.txt
cp .env.example .env
streamlit run app.py
```

## Status
Local portfolio prototype intended to run with Ollama and optional SMTP settings in `.env`.
