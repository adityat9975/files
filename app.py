import os
import json
import streamlit as st
import pandas as pd
import openpyxl
from dotenv import load_dotenv
from datetime import datetime
from openai import OpenAI

load_dotenv()

# --- Configuration ---
EXCEL_FILE = "leads_crm.xlsx"
KB_FILE = "knowledge_base.json"
PROMPT_FILE = "prompt_config.json"
MODEL = "llama-3.3-70b-versatile"

st.set_page_config(page_title="AI Voice Sales Agent", layout="wide")

# --- Helper Functions ---
@st.cache_data(ttl=2)
def load_leads_df():
    return pd.read_excel(EXCEL_FILE, sheet_name="Leads")

def load_json(path):
    with open(path) as f:
        return json.load(f)

def get_client():
    return OpenAI(
        api_key=os.getenv("GROQ_API_KEY"),
        base_url="https://api.groq.com/openai/v1"
    )

def call_llm(client, messages):
    resp = client.chat.completions.create(model=MODEL, messages=messages, temperature=0.6)
    return resp.choices[0].message.content.strip()

def update_excel_row(lead_id, result):
    wb = openpyxl.load_workbook(EXCEL_FILE)
    ws = wb["Leads"]
    col_map = {"call_status": 5, "lead_qualification": 6, "conversation_summary": 7,
               "customer_requirements": 8, "objections_raised": 9,
               "follow_up_date": 10, "meeting_datetime": 11}
    for row in range(2, ws.max_row + 1):
        if ws.cell(row=row, column=1).value == lead_id:
            for key, col in col_map.items():
                ws.cell(row=row, column=col, value=result.get(key, ""))
            ws.cell(row=row, column=12, value=datetime.now().strftime("%d-%b-%Y %I:%M %p"))
            break
    wb.save(EXCEL_FILE)
    st.cache_data.clear()

# --- Main Layout ---
st.title("📞 AI Voice Sales Agent")

with st.sidebar:
    st.subheader("Configuration")
    api_key = st.text_input("GROQ API Key", type="password", value=os.getenv("GROQ_API_KEY", ""))
    if api_key:
        os.environ["GROQ_API_KEY"] = api_key
        st.success("API Key Loaded")

tab1, tab2 = st.tabs(["📊 CRM Dashboard", "🎙️ Call Interface"])

# --- TAB 1: DASHBOARD ---
with tab1:
    st.subheader("Lead Management View")
    df = load_leads_df()
    
    # Summary Metrics
    c1, c2, c3, c4 = st.columns(4)
    c1.metric("Total Leads", len(df))
    c2.metric("Pending", (df["Call Status"] == "Pending").sum())
    c3.metric("Completed", (df["Call Status"] == "Completed").sum())
    c4.metric("Qualified", (df["Lead Qualification"] == "Qualified").sum())

    st.write("---")
    status_filter = st.multiselect("Filter by Status", options=df["Call Status"].dropna().unique().tolist())
    filtered_df = df[df["Call Status"].isin(status_filter)] if status_filter else df
    st.dataframe(filtered_df, use_container_width=True, hide_index=True)

# --- TAB 2: CALL INTERFACE ---
with tab2:
    st.subheader("Live Call Simulation")
    df = load_leads_df()
    pending = df[(df["Call Status"] == "Pending") & (df["Opted Out"].astype(str).str.lower() != "yes")]

    if pending.empty:
        st.info("All leads have been contacted.")
    else:
        lead_choice = st.selectbox("Select a lead to contact:", pending["Name"] + " (" + pending["Lead ID"].astype(str) + ")")
        lead_id = int(lead_choice.split("(")[-1].strip(")"))
        lead_row = pending[pending["Lead ID"] == lead_id].iloc[0]

        if st.button("Start New Call", type="primary"):
            kb, cfg = load_json(KB_FILE), load_json(PROMPT_FILE)
            system_prompt = f"{cfg['system_prompt'].format(company_name=kb['company_name'])}\nKnowledge base: {json.dumps(kb)}\nQualifying questions: {cfg['qualifying_questions']}"
            opening = f"Hi {lead_row['Name']}, this is {cfg['agent_name']} from {kb['company_name']}. Do you have a moment?"
            st.session_state["messages"] = [{"role": "system", "content": system_prompt}, {"role": "assistant", "content": opening}]
            st.session_state["active_lead_id"] = lead_id
            st.session_state["call_ended"] = False

        if "messages" in st.session_state and st.session_state.get("active_lead_id") == lead_id:
            for m in st.session_state["messages"][1:]:
                with st.chat_message("assistant" if m["role"] == "assistant" else "user"):
                    st.write(m["content"])

            if not st.session_state.get("call_ended"):
                user_msg = st.chat_input("Type customer response...")
                if user_msg:
                    st.session_state["messages"].append({"role": "user", "content": user_msg})
                    client = get_client()
                    reply = call_llm(client, st.session_state["messages"])
                    st.session_state["messages"].append({"role": "assistant", "content": reply})
                    st.rerun()

                if st.button("End Call & Save Data"):
                    # Extract and update
                    transcript = "\n".join(f"{m['role']}: {m['content']}" for m in st.session_state["messages"][1:])
                    extraction_prompt = load_json(PROMPT_FILE)["closing_prompt"] + f"\n\n{transcript}"
                    raw = call_llm(get_client(), [{"role": "user", "content": extraction_prompt}]).replace("```json", "").replace("```", "").strip()
                    try:
                        update_excel_row(lead_id, json.loads(raw))
                    except:
                        update_excel_row(lead_id, {"call_status": "Completed", "conversation_summary": "Auto-processed"})
                    st.session_state["call_ended"] = True
                    st.rerun()
            else:
                st.success("Call finalized and saved to CRM.")





