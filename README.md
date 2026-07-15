# AI Voice Sales Agent — Excel CRM

## What this is
A working demo of the full pipeline: reads leads from Excel → AI has a sales
conversation → auto-summarizes → writes results back to Excel.
Runs as a **simulated call** (typed input instead of a real phone line) so it
can be demoed instantly. Swap in real STT/TTS later — see "Going fully voice" below.

## Files
- `leads_crm.xlsx` — the CRM (lead list + call results)
- `knowledge_base.json` — company info, pricing, FAQs, objection responses
- `prompt_config.json` — agent persona, qualifying questions, summary format
- `main.py` — runs the calls and updates Excel

## Setup (5 minutes)
```bash
pip install openpyxl openai
export OPENAI_API_KEY="your-key-here"
python3 main.py
```

## How it works
1. Loops through `leads_crm.xlsx`, picks rows where **Call Status = Pending**
   and **Opted Out ≠ Yes**.
2. For each lead: AI opens the call, asks qualifying questions from
   `prompt_config.json`, answers using `knowledge_base.json`, handles objections.
3. You type replies in the terminal (stand-in for the customer's voice).
   Type `bye` to end normally, `noanswer` to simulate a missed call.
4. AI reads the full transcript and extracts: call status, qualification,
   summary, requirements, objections, follow-up date, meeting date/time.
5. Excel is updated and saved immediately after every call.

## Going fully voice (if time allows)
- **STT**: replace `listen()` in `main.py` with Whisper transcribing mic audio.
- **TTS**: replace `speak()` with Piper (local) or ElevenLabs free tier.
- **Telephony**: add Twilio to actually dial numbers — everything else
  (LLM logic, Excel updates) stays unchanged.
- **Orchestration**: wrap this in an n8n workflow if the task specifically
  asks for n8n — Excel node + a webhook to trigger this script per lead.

## Demo video script (3-5 min)
1. Show `leads_crm.xlsx` with 2 "Pending" leads (30s)
2. Run `python3 main.py`, do one full conversation as the customer (2 min)
3. Show Excel auto-updated with all fields filled (1 min)
4. Briefly show `knowledge_base.json` / `prompt_config.json` as the
   configuration layer (30s)
