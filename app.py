"""
Frontend for the AI Voice Sales Agent.
Run: streamlit run app.py
Tab 1 - Dashboard: live view of leads_crm.xlsx
Tab 2 - Call Interface: chat-style simulated call with the AI agent
"""
import os
import json
import streamlit as st
import pandas as pd
import openpyxl
from dotenv import load_dotenv
from datetime import datetime
from openai import OpenAI

load_dotenv()

EXCEL_FILE = "leads_crm.xlsx"
KB_FILE = "knowledge_base.json"
PROMPT_FILE = "prompt_config.json"
MODEL = "llama-3.3-70b-versatile"

st.set_page_config(page_title="AI Voice Sales Agent", layout="wide")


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


st.title("📞 AI Voice Sales Agent — CRM")

with st.sidebar:
    st.subheader("Setup")
    api_key = st.text_input("GROQ API Key", type="password", value=st.session_state.get("GROQ_API_KEY", ""))
    if api_key:
        st.session_state["OPENAI_API_KEY"] = api_key
        st.success("Key set for this session")

tab1, tab2 = st.tabs(["📊 Dashboard", "🎙️ Call Interface"])

# ---------------- TAB 1: DASHBOARD ----------------
with tab1:
    df = load_leads_df()
    c1, c2, c3, c4 = st.columns(4)
    c1.metric("Total Leads", len(df))
    c2.metric("Pending", (df["Call Status"] == "Pending").sum())
    c3.metric("Completed", (df["Call Status"] == "Completed").sum())
    c4.metric("Qualified", (df["Lead Qualification"] == "Qualified").sum())

    st.divider()
    status_filter = st.multiselect("Filter by Call Status", options=df["Call Status"].dropna().unique().tolist())
    filtered = df[df["Call Status"].isin(status_filter)] if status_filter else df
    st.dataframe(filtered, use_container_width=True, hide_index=True)

# ---------------- TAB 2: CALL INTERFACE ----------------
with tab2:
    df = load_leads_df()
    pending = df[(df["Call Status"] == "Pending") & (df["Opted Out"].astype(str).str.lower() != "yes")]

    if pending.empty:
        st.info("No pending leads to call.")
    else:
        lead_choice = st.selectbox("Select lead to call", pending["Name"] + " (" + pending["Lead ID"].astype(str) + ")")
        lead_id = int(lead_choice.split("(")[-1].strip(")"))
        lead_row = pending[pending["Lead ID"] == lead_id].iloc[0]

        if st.button("📞 Start Call", type="primary"):
            client = get_client()
            if not client:
                st.error("Enter your OpenAI API key in the sidebar first.")
            else:
                kb = load_json("knowledge_base.json")
                cfg = load_json("prompt_config.json")
                system_prompt = cfg["system_prompt"].format(company_name=kb["company_name"])
                system_prompt += f"\nKnowledge base: {json.dumps(kb)}"
                system_prompt += f"\nQualifying questions to weave in naturally: {cfg['qualifying_questions']}"
                opening = f"Hi {lead_row['Name']}, this is {cfg['agent_name']} calling from {kb['company_name']}. Do you have a quick minute?"
                st.session_state["messages"] = [
                    {"role": "system", "content": system_prompt},
                    {"role": "assistant", "content": opening},
                ]
                st.session_state["active_lead_id"] = lead_id
                st.session_state["call_ended"] = False

        if "messages" in st.session_state and st.session_state.get("active_lead_id") == lead_id:
            for m in st.session_state["messages"][1:]:
                role = "assistant" if m["role"] == "assistant" else "user"
                with st.chat_message(role, avatar="🤖" if role == "assistant" else "🧑"):
                    st.write(m["content"])

            def end_call_and_save():
                cfg = load_json("prompt_config.json")
                transcript = "\n".join(f"{m['role']}: {m['content']}" for m in st.session_state["messages"][1:])
                extraction_prompt = cfg["closing_prompt"] + f"\n\nTranscript:\n{transcript}"
                client = get_client()
                raw = call_llm(client, [{"role": "user", "content": extraction_prompt}])
                raw = raw.replace("```json", "").replace("```", "").strip()
                try:
                    result = json.loads(raw)
                except json.JSONDecodeError:
                    result = {"call_status": "Completed", "lead_qualification": "Unclear",
                               "conversation_summary": raw[:200]}
                update_excel_row(lead_id, result)
                st.session_state["call_ended"] = True
                st.session_state["last_result"] = result

            if not st.session_state.get("call_ended"):
                user_msg = st.chat_input("Type customer reply...")
                if user_msg:
                    st.session_state["messages"].append({"role": "user", "content": user_msg})

                    if user_msg.strip().lower() in ["bye", "exit", "goodbye", "end call"]:
                        st.session_state["messages"].append({"role": "assistant", "content": "Thank you for your time. Have a great day!"})
                        end_call_and_save()
                        st.rerun()
                    else:
                        client = get_client()
                        reply = call_llm(client, st.session_state["messages"])
                        st.session_state["messages"].append({"role": "assistant", "content": reply})
                        st.rerun()

                if st.button("🔚 End Call & Save to CRM"):
                    end_call_and_save()
                    st.rerun()
            else:
                st.success("📴 Call disconnected — saved to CRM ✅")
                if "last_result" in st.session_state:
                    st.json(st.session_state["last_result"])