# 🤖 LLM Analysis — Autonomous Quiz Solver Agent

> **An autonomous AI agent** that receives a quiz URL and independently scrapes, analyses, executes code, and submits answers — chaining through multi-step tasks until completion.

[![Python](https://img.shields.io/badge/Python-3.12+-3776AB?style=flat&logo=python&logoColor=white)](https://python.org)
[![FastAPI](https://img.shields.io/badge/FastAPI-0.121+-009688?style=flat&logo=fastapi&logoColor=white)](https://fastapi.tiangolo.com)
[![LangGraph](https://img.shields.io/badge/LangGraph-Orchestration-FF6B35?style=flat)](https://github.com/langchain-ai/langgraph)
[![Gemini](https://img.shields.io/badge/LLM-Gemini_2.5_Flash-4285F4?style=flat&logo=google&logoColor=white)](https://aistudio.google.com)
[![Docker](https://img.shields.io/badge/Docker-Ready-2496ED?style=flat&logo=docker&logoColor=white)](https://www.docker.com)
[![License](https://img.shields.io/badge/License-MIT-green?style=flat)](LICENSE)

---

## 📌 Overview

Built for the **TDS (Tools in Data Science)** course at **IIT Madras**, this project implements a fully autonomous LLM agent capable of solving multi-step, data-driven quiz challenges — without any human intervention between steps.

Given a single URL, the agent:

1. Fetches and parses quiz instructions (including JS-rendered pages)
2. Decides which tool to use — scraping, file download, code execution, or API calls
3. Generates and runs Python code to analyse or transform data
4. Submits the answer programmatically
5. Extracts the next quiz URL and repeats — up to **200 recursive steps**

**LLM backbone:** Google Gemini 2.5 Flash  
**Orchestration:** LangGraph stateful agent loop  
**Deployment:** Docker + Hugging Face Spaces

---

## 🏗️ Architecture

```
┌────────────────────────────────────────────────────────────┐
│                        FastAPI Server                      │
│              POST /solve   ·   GET /healthz                │
└───────────────────────────┬────────────────────────────────┘
                            │
                            ▼
┌────────────────────────────────────────────────────────────┐
│              LangGraph Agent  (Gemini 2.5 Flash)           │
│                                                            │
│   ┌──────────────────────────────────────────────────┐    │
│   │              Reasoning Loop                      │    │
│   │   Load task → Select tool → Execute → Observe   │    │
│   │   → Submit answer → Extract next URL → Repeat   │    │
│   └──────────────────────────────────────────────────┘    │
│                                                            │
│   Tools available:                                         │
│   ┌────────────┐ ┌────────────┐ ┌──────────────────────┐  │
│   │ Web Scraper│ │  File DL   │ │  Code Gen + Execute  │  │
│   │(Playwright)│ │ PDF/CSV/img│ │  (isolated Python)   │  │
│   └────────────┘ └────────────┘ └──────────────────────┘  │
│   ┌────────────┐ ┌────────────────────────────────────┐   │
│   │ POST Req   │ │  Dependency Installer (uv add)     │   │
│   │ (submit)   │ │  Installs packages on the fly      │   │
│   └────────────┘ └────────────────────────────────────┘   │
└────────────────────────────────────────────────────────────┘
```

---

## ✨ Features

| Capability | Details |
|-----------|---------|
| 🧠 Autonomous reasoning | LangGraph loop with Gemini 2.5 Flash; up to 200 recursive steps |
| 🌐 JS-rendered scraping | Playwright-based browser automation handles dynamic pages |
| 🐍 Code generation & execution | Agent writes and runs Python in an isolated environment |
| 📥 File handling | Downloads PDFs, CSVs, and images as needed |
| 📦 Dynamic dependency install | Installs missing packages at runtime via `uv add` |
| 📬 Auto submission | POSTs answers back to the quiz evaluator |
| 🔁 Multi-step chaining | Recursively follows quiz chains until termination |
| 🐳 Docker-ready | One-command containerised deployment |

---

## 🧠 How the Agent Works

```
┌─────────────────────────────────────────────────────────┐
│                    Agent Reasoning Loop                  │
│                                                          │
│  1. Receive quiz URL via POST /solve                     │
│  2. Scrape instructions (handles JS rendering)           │
│  3. Gemini 2.5 Flash plans the solution strategy        │
│  4. Select & invoke the right tool:                      │
│       • web_scraper   → for HTML/text data               │
│       • download_file → for PDFs, CSVs, datasets        │
│       • run_code      → for analysis, transforms, plots  │
│       • send_request  → to submit answers                │
│       • add_deps      → if a library is missing          │
│  5. Observe tool output, update shared state             │
│  6. Submit answer → extract next URL                     │
│  7. Repeat from step 2 until chain ends                  │
└─────────────────────────────────────────────────────────┘
```

**State management:** LangGraph stores the full conversation and tool-call history across all steps, so the agent retains context across the entire quiz chain.

---

## 🛠️ Tools & Capabilities

### `get_rendered_html` — Web Scraper
- Uses **Playwright** for full JavaScript rendering
- Handles SPAs, lazy-loaded content, and cookie banners
- Returns clean HTML for downstream parsing

### `download_file` — File Downloader
- Fetches PDFs, CSVs, images, and other binary files
- Saves to working directory for the code executor to use

### `run_code` — Python Code Executor
- Agent **generates** Python code and **immediately runs** it
- Returns `stdout` + `stderr` for the LLM to interpret
- Operates in an isolated subprocess environment

### `send_request` — Answer Submitter
- POSTs structured answers to the quiz evaluator endpoint
- Includes retry logic and error handling

### `add_dependencies` — Runtime Installer
- Runs `uv add <package>` on the fly when a library is missing
- Eliminates the need to pre-declare every possible dependency

---

## 📁 Project Structure

```
LLM-Analysis-Project/
├── main.py                    # FastAPI server entry point
├── agent.py                   # LangGraph agent definition & loop
├── shared_store.py            # Shared state across agent steps
├── pyproject.toml             # Dependencies (managed with uv)
├── uv.lock
├── Dockerfile
├── .python-version            # Python 3.12+
├── .env                       # API keys (not in repo)
├── tools/
│   ├── web_scraper.py         # Playwright-based scraping
│   ├── code_generate_and_run.py  # Python code execution
│   ├── download_file.py       # File fetching
│   ├── send_request.py        # Answer submission
│   └── add_dependencies.py   # Dynamic package install
└── utils/
    └── ...                    # Shared helpers
```

---

## ⚙️ Configuration

Create a `.env` file in the project root:

```env
EMAIL=your.email@example.com
SECRET=your_secret_string
GOOGLE_API_KEY=your_gemini_api_key_here
```

Get a free Gemini API key at: [aistudio.google.com/app/apikey](https://aistudio.google.com/app/apikey)

---

## ▶️ Getting Started

### Option A — Using `uv` (recommended)

```bash
# 1. Clone
git clone https://github.com/jhapiyush44/LLM-Analysis-Project.git
cd LLM-Analysis-Project

# 2. Install dependencies
pip install uv
uv sync

# 3. Install Playwright browser
uv run playwright install chromium

# 4. Start the server
uv run main.py
```

Server runs at: `http://0.0.0.0:7860`

### Option B — Using pip

```bash
python -m venv venv
source venv/bin/activate       # Windows: venv\Scripts\activate
pip install -e .
playwright install chromium
python main.py
```

---

## 🚀 Usage

### Trigger the agent

```bash
curl -X POST http://localhost:7860/solve \
  -H "Content-Type: application/json" \
  -d '{
    "email": "your.email@example.com",
    "secret": "your_secret_string",
    "url": "https://tds-llm-analysis.s-anand.net/demo"
  }'
```

**Response:**

```json
{"status": "ok"}
```

### Health check

```bash
curl http://localhost:7860/healthz
```

---

## 🌐 API Reference

| Endpoint | Method | Description |
|----------|--------|-------------|
| `/solve` | `POST` | Starts the autonomous quiz-solving agent |
| `/healthz` | `GET` | Service liveness check |

### `/solve` — Request Body

| Field | Type | Description |
|-------|------|-------------|
| `email` | string | Your registered email |
| `secret` | string | Your quiz secret token |
| `url` | string | The quiz URL to start from |

---

## 🐳 Docker Deployment

```bash
# Build
docker build -t llm-analysis-agent .

# Run
docker run -p 7860:7860 \
  -e EMAIL="your.email@example.com" \
  -e SECRET="your_secret_string" \
  -e GOOGLE_API_KEY="your_api_key" \
  llm-analysis-agent
```

To deploy on **Hugging Face Spaces**, simply push this repository — the Dockerfile is already configured for port `7860`.

---

## 🔮 Roadmap

- [ ] Support for vision-based tasks (screenshot + image analysis)
- [ ] Parallel tool execution for multi-branch quizzes
- [ ] Structured logging + agent trace viewer
- [ ] Swap LLM backend (OpenAI / Claude / local Ollama)
- [ ] Web UI for task submission and agent trace inspection

---

## 👨‍💻 Author

**Piyush Jha** — ML Engineer  
[GitHub](https://github.com/jhapiyush44) · [LinkedIn](https://linkedin.com/in/piyush-jha-3904a81a6/) · jhapiyush44@gmail.com

---

*If you found this project useful, consider leaving a ⭐ — it helps others discover the work!*
