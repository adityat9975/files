# 📞 AI Voice(CHAT) Sales Agent — Excel CRM

An AI-powered sales agent that conducts natural sales conversations, qualifies leads, books meetings, and automatically updates an Excel sheet as the CRM — with a Streamlit dashboard + chat-style call interface.

> **Note:** Calls are currently **simulated** (chat-based) instead of real phone calls, to demo the full pipeline without needing Twilio/telephony setup. The AI logic, qualification, and Excel automation are fully functional.

---

## 🎯 Features

- Reads leads from Excel, processes only **Pending** leads, skips **Opted Out** ones
- Natural AI sales conversation using Groq's Llama 3.3 70B model
- Qualifies leads using predefined questions
- Answers questions from a company knowledge base
- Handles objections naturally
- Auto-disconnects and saves to CRM when customer says "bye" / "exit" / "goodbye"
- Updates Excel after every call: status, qualification, summary, requirements, objections, follow-up date, meeting date/time, timestamp
- Streamlit frontend with a live Dashboard tab + Call Interface tab

---

## 🗂️ Project Structure

```
├── app.py                 # Streamlit frontend (Dashboard + Call Interface)
├── main.py                # Terminal version of the agent
├── leads_crm.xlsx         # Excel CRM (lead list + call results)
├── knowledge_base.json    # Company info, pricing, FAQs, objection responses
├── prompt_config.json     # Agent persona, qualifying questions, summary format
├── .env                   # Your Groq API key (not committed to GitHub)
├── .gitignore
└── requirements.txt
```

---

## ⚙️ Setup — Step by Step

### 1. Clone the repo
```bash
git clone https://github.com/<your-username>/<your-repo>.git
cd <your-repo>
```

### 2. Create a virtual environment
```bash
python -m venv .venv
.venv\Scripts\activate      # Windows
source .venv/bin/activate   # Mac/Linux
```

### 3. Install dependencies
```bash
pip install -r requirements.txt
```

### 4. Get a free Groq API key
- Go to https://console.groq.com/keys
- Sign up (free) and generate an API key

### 5. Add your API key
Create a file named `.env` in the project root:
```
GROQ_API_KEY=your_key_here
```

### 6. Run the app
```bash
streamlit run app.py
```
Open the URL shown in the terminal (usually `http://localhost:8501`).

---

## 🖥️ Using the App

**Dashboard tab** — live lead stats (Total / Pending / Completed / Qualified) + filterable CRM table.

**Call Interface tab**
1. Select a pending lead from the dropdown
2. Click **Start Call** — the AI opens the conversation
3. Type replies as the customer
4. Type `bye`, `exit`, `goodbye`, or `end call` to disconnect — CRM updates automatically
   (or click **End Call & Save to CRM** manually)

---

## 📊 Excel CRM Columns

| Column | Description |
|---|---|
| Lead ID, Name, Phone, Email | Lead details (fill manually) |
| Call Status | Pending / Completed / No Answer |
| Lead Qualification | Qualified / Not Qualified / Unclear |
| Conversation Summary | Auto-filled by AI |
| Customer Requirements | Auto-filled by AI |
| Objections Raised | Auto-filled by AI |
| Follow-up Date | Auto-filled if not interested |
| Meeting Date & Time | Auto-filled if booked |
| Last Contacted Timestamp | Auto-filled after every call |
| Opted Out | Yes/No — set manually to skip a lead |

### Adding new leads
Add a new row in `leads_crm.xlsx` with `Call Status = Pending` and `Opted Out = No`. Leave the rest blank — the AI fills it after the call.

---

## 🚀 Roadmap — Making it a Real Voice Agent

| Component | Current | Real Version |
|---|---|---|
| Telephony | Simulated chat | Twilio (outbound calls) |
| Speech-to-Text | Typed input | Whisper |
| Text-to-Speech | Text bubble | Piper (local) or ElevenLabs |
| Orchestration | Streamlit | n8n workflow (optional) |

The LLM logic and Excel automation stay identical — only the input/output layer changes.

---

## 🛠️ Tech Stack

- **LLM**: Groq API (Llama 3.3 70B — free & fast)
- **Frontend**: Streamlit
- **Excel**: openpyxl, pandas
- **Config**: python-dotenv

---

## 📄 requirements.txt
```
streamlit
pandas
openpyxl
openai
python-dotenv
```