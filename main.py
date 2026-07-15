"""
AI Voice Sales Agent - Excel CRM
Simulated call demo: text-based turn loop stands in for real audio.
Swap in Whisper (STT) and Piper/ElevenLabs (TTS) using the marked hooks
to make it a real voice call - the LLM + Excel logic stays identical.
"""


import json
import os
import openpyxl
from datetime import datetime
from datetime import datetime, timedelta
from openai import OpenAI
from dotenv import load_dotenv

load_dotenv()

client = OpenAI(
    api_key=os.getenv("GROQ_API_KEY"),
    base_url="https://api.groq.com/openai/v1"
)

MODEL = "llama-3.3-70b-versatile"

EXCEL_FILE = "leads_crm.xlsx"
KB_FILE = "knowledge_base.json"
PROMPT_FILE = "prompt_config.json"



def load_json(path):
    with open(path, "r") as f:
        return json.load(f)


def speak(text):
    """TTS HOOK: replace print() with Piper/ElevenLabs audio playback."""
    print(f"\n🤖 Agent: {text}")


def listen():
    """STT HOOK: replace input() with Whisper transcription of mic audio."""
    return input("🧑 Customer: ")


def call_llm(messages):
    resp = client.chat.completions.create(model=MODEL, messages=messages, temperature=0.6)
    return resp.choices[0].message.content.strip()


def run_call(lead, kb, cfg):
    system_prompt = cfg["system_prompt"].format(company_name=kb["company_name"])
    system_prompt += f"\nKnowledge base: {json.dumps(kb)}"
    system_prompt += f"\nQualifying questions to weave in naturally: {cfg['qualifying_questions']}"

    messages = [{"role": "system", "content": system_prompt}]
    opening = f"Hi {lead['name']}, this is {cfg['agent_name']} calling from {kb['company_name']}. Do you have a quick minute?"
    speak(opening)
    messages.append({"role": "assistant", "content": opening})

    print("(Type 'bye' to end the call, 'noanswer' to simulate no pickup)\n")
    while True:
        user_msg = listen()
        if user_msg.strip().lower() == "noanswer":
            return finalize_call(messages, cfg, no_answer=True)
        messages.append({"role": "user", "content": user_msg})
        reply = call_llm(messages)
        speak(reply)
        messages.append({"role": "assistant", "content": reply})
        if user_msg.strip().lower() == "bye":
            return finalize_call(messages, cfg)


def finalize_call(messages, cfg, no_answer=False):
    if no_answer:
        next_call = (datetime.now() + timedelta(hours=24)).strftime("%d-%b-%Y %I:%M %p")
        return {
            "call_status": "No Answer", "lead_qualification": "Unclear",
            "conversation_summary": "No answer", "customer_requirements": "None",
            "objections_raised": "None", "follow_up_date": "None", "meeting_datetime": "None",
        }
    transcript = "\n".join(f"{m['role']}: {m['content']}" for m in messages[1:])
    extraction_prompt = cfg["closing_prompt"] + f"\n\nTranscript:\n{transcript}"
    raw = call_llm([{"role": "user", "content": extraction_prompt}])
    raw = raw.replace("```json", "").replace("```", "").strip()
    try:
        return json.loads(raw)
    except json.JSONDecodeError:
        return {
            "call_status": "Completed", "lead_qualification": "Unclear",
            "conversation_summary": raw[:200], "customer_requirements": "None",
            "objections_raised": "None", "follow_up_date": "None", "meeting_datetime": "None",
        }


def update_excel(ws, row_idx, result):
    col_map = {
        "call_status": 5, "lead_qualification": 6, "conversation_summary": 7,
        "customer_requirements": 8, "objections_raised": 9, "follow_up_date": 10,
        "meeting_datetime": 11,
    }
    for key, col in col_map.items():
        ws.cell(row=row_idx, column=col, value=result.get(key, ""))
    ws.cell(row=row_idx, column=12, value=datetime.now().strftime("%d-%b-%Y %I:%M %p"))


def main():
    kb = load_json(KB_FILE)
    cfg = load_json(PROMPT_FILE)
    wb = openpyxl.load_workbook(EXCEL_FILE)
    ws = wb["Leads"]

    for row_idx in range(2, ws.max_row + 1):
        status = ws.cell(row=row_idx, column=5).value
        opted_out = ws.cell(row=row_idx, column=13).value
        next_call_time = ws.cell(row=row_idx, column=10).value  # follow_up_date column
        if status != "Pending" or str(opted_out).strip().lower() == "yes":
            continue

        if next_call_time:
            try:
                next_time = datetime.strptime(next_call_time, "%d-%b-%Y %I:%M %p")
                if datetime.now() < next_time:
                    print(f"⏭️  Skipping {ws.cell(row=row_idx, column=2).value} - next call at {next_call_time}")
                    continue
            except:
                pass

        lead = {"name": ws.cell(row=row_idx, column=2).value, "phone": ws.cell(row=row_idx, column=3).value}
        print(f"\n===== Calling {lead['name']} ({lead['phone']}) =====")
        result = run_call(lead, kb, cfg)
        update_excel(ws, row_idx, result)
        wb.save(EXCEL_FILE)
        print(f"✅ CRM updated for {lead['name']}")

    print("\nAll pending leads processed.")


if __name__ == "__main__":
    main()
