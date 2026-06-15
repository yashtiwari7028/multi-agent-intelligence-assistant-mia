# 🤖 Multi-Agent Intelligence Assistant (MIA)

<div align="center">
  
  [![React](https://img.shields.io/badge/React-20232A?style=for-the-badge&logo=react&logoColor=61DAFB)](#)
  [![FastAPI](https://img.shields.io/badge/FastAPI-005571?style=for-the-badge&logo=fastapi)](#)
  [![LangGraph](https://img.shields.io/badge/LangGraph-1C1C1C?style=for-the-badge&logo=python&logoColor=white)](#)
  [![Ollama](https://img.shields.io/badge/Ollama-llama3.2:3b-black?style=for-the-badge&logo=ollama&logoColor=white)](#)

  **MIA — Ask complex questions, analyze datasets and documents, and get comprehensive, fact-checked reports — powered by 6 specialized AI agents running entirely on your machine.**

</div>

---

## 📌 What is MIA?

**MIA (Multi-Agent Intelligence Assistant)** is a multi-agent architecture built with LangGraph and Ollama (local LLMs). Unlike a standard chatbot, MIA automatically spins up a team of specialized AI agents that collaborate to solve your query. They browse the internet in real-time, analyze CSV/Excel/PDF files, synthesize findings, logically verify the facts, and output a professional markdown report — all running locally with no API keys required.

---

## ✨ Key Features

| Feature | Description |
| :--- | :--- |
| **🌐 Web Research** | Real-time internet access via DuckDuckGo to pull live data. |
| **📊 Data Analysis** | Upload CSV/Excel files and let the Data Analyst agent run statistical checks via pandas. |
| **🤖 6-Agent Pipeline** | Dedicated agents for Planning, Research, Analysis, Synthesis, Fact-Checking, and Writing. |
| **⚡ Local Inference** | Powered by Ollama (llama3.2:3b) — runs entirely on your machine, no API key needed. |
| **🔄 Auto-Correction Loop** | The FactChecker agent reviews the report and forces rewrites if it detects hallucinations. |
| **🔌 MCP Integration** | Implements the **Model Context Protocol (MCP)** for file reading (PDF, CSV, DOCX) and web search. |

---

## 🏗️ Architecture & Workflow

The system utilizes a directed acyclic graph (DAG) via **LangGraph** to route the workflow between agents intelligently.

```mermaid
graph TD
    User([User Query + Optional File]) --> Planner[🧠 Planner Agent]
    
    Planner --> |Routes Path| Router{Workflow Router}
    
    Router -->|Needs Web Data| Researcher[🌐 Researcher Agent]
    Router -->|Needs File Data| DataAnalyst[📊 Data Analyst Agent]
    
    Researcher --> Synthesizer[🧩 Synthesizer Agent]
    DataAnalyst --> Synthesizer
    
    Synthesizer --> FactChecker[⚖️ Fact Checker Agent]
    
    FactChecker -->|Fail: Hallucination| Researcher
    FactChecker -->|Pass| Writer[✍️ Writer Agent]
    
    Writer --> Final([📄 Final Markdown Report])
```

### Agent Roles & Temperature Profiles

| Agent | Model Temp | Primary Role |
|-------|-----------|------|
| **Planner** | `0.3` (Precise) | Analyzes query, creates execution plan, routes to necessary agents. |
| **Researcher** | `0.5` (Balanced) | Executes DuckDuckGo queries, reads web pages, extracts context. |
| **Data Analyst** | `0.3` (Precise) | Writes and executes Python pandas code to extract stats from files. |
| **Synthesizer** | `0.6` (Creative) | Merges disparate data points into cohesive, logical insights. |
| **FactChecker** | `0.1` (Strict) | Adversarial QA loop. Flags logical leaps or missing citations. |
| **Writer** | `0.5` (Balanced) | Formats the final output into a professional, readable Markdown report. |

---

## 🚀 Installation & Local Development

### Prerequisites
- Python 3.11+
- Node.js 20+
- [Ollama](https://ollama.com) installed and running

### 1. Backend Setup (FastAPI & LangGraph)

```bash
# Clone the repository
git clone https://github.com/yashtiwari7028/multi-agent-intelligence-assistant-mia.git
cd multi-agent-intelligence-assistant-mia

# Pull the local model (one-time)
ollama pull llama3.2:3b

# Create Virtual Environment & Install Dependencies
python -m venv venv
source venv/bin/activate  # On Windows: venv\Scripts\activate
pip install -r requirements.txt

# Run the full stack (backend + frontend)
./start.sh
```

### 2. Frontend Setup (React & Vite)

```bash
# Open a new terminal and navigate to frontend
cd frontend

# Install dependencies
npm install

# Start the dev server
npm run dev
```

The React frontend runs at `http://localhost:5173` and the FastAPI backend at `http://localhost:8000`.

---

## 💻 CLI Usage

You can also bypass the frontend and run the system directly from the terminal:

```bash
# Basic Research
python cli.py "What are the latest breakthroughs in Quantum Computing?"

# Research with File Analysis
python cli.py "Analyze these survey results and find the top 3 trends" --data survey.csv

# Save Output to File
python cli.py "History of AI" --output reports/history.md
```

---

## 🧪 Testing

```bash
pytest tests/ -v
```

---

## 👨‍💻 Author

**Yash Tiwari**

[![GitHub](https://img.shields.io/badge/GitHub-Follow-black?style=flat&logo=github)](https://github.com/yashtiwari7028)

---

<div align="center">
⭐ Star this repo if you found it helpful!
</div>
