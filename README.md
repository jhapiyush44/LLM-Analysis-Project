# **LLM Analysis – Autonomous Quiz Solver Agent**

[![License: MIT](https://img.shields.io/badge/License-MIT-yellow.svg)](https://opensource.org/licenses/MIT)
![Python 3.12+](https://img.shields.io/badge/Python-3.12+-blue)
![FastAPI](https://img.shields.io/badge/FastAPI-0.121.3+-green)
![LangGraph](https://img.shields.io/badge/LangGraph-Orchestration-orange)
![Gemini 2.5 Flash](https://img.shields.io/badge/LLM-Gemini%202.5%20Flash-red)

An autonomous agent built with **LangGraph**, **LangChain**, and **Gemini 2.5 Flash**, capable of solving multi-step data-driven quizzes involving scraping, analysis, visualization, and Python code execution.

---

## 📌 **Table of Contents**
- [Overview](#overview)
- [Architecture](#architecture)
- [Features](#features)
- [Project Structure](#project-structure)
- [Installation](#installation)
- [Configuration](#configuration)
- [Usage](#usage)
- [API Endpoints](#api-endpoints)
- [Tools & Capabilities](#tools--capabilities)
- [Docker Deployment](#docker-deployment)
- [How It Works](#how-it-works)
- [License](#license)

---

## 🔍 **Overview**

This project was developed for the **TDS (Tools in Data Science)** course at IIT Madras.  
It autonomously solves multi-step quiz tasks that involve:

- **Data sourcing** – scraping, API calls, file downloads  
- **Cleaning & preprocessing** – text, PDFs, tabular data  
- **Analysis** – stats, ML, transformations  
- **Visualization** – plots + insights  
- **Automated submission** – POST requests to evaluators  
- **Recursive multi-page reasoning** – agent continues until quiz chain ends  

The system uses **Google Gemini 2.5 Flash** to orchestrate tool usage and reasoning.

---

## 🏗️ **Architecture**

```
┌─────────────┐
│   FastAPI   │  ← Receives POST /solve requests
└──────┬──────┘
       │
       ▼
┌─────────────┐
│   Agent     │  ← LangGraph + Gemini 2.5 Flash
└──────┬──────┘
       │
       ├────────────┬────────────┬─────────────┬──────────────┐
       ▼            ▼            ▼             ▼              ▼
 [Scraper]   [Downloader]  [Code Exec]   [POST Req]   [Add Deps]
```

### **Key Components**
- **FastAPI Server** — handles incoming tasks  
- **LangGraph Agent** — full reasoning loop  
- **Toolset** — scraping, downloading, execution, networking  
- **Gemini 2.5 Flash** — planning + intelligence  

---

## ✨ **Features**

- ✔ Fully autonomous multi-step quiz solver  
- ✔ JavaScript rendering (Playwright)  
- ✔ Python **code generation + execution**  
- ✔ File downloading (PDF/CSV/images)  
- ✔ Auto dependency installation  
- ✔ Rate-limit safe  
- ✔ Docker-ready  
- ✔ Robust retry mechanism  

---

## 📁 **Project Structure**

```
LLM-Analysis-Project/
├── agent.py
├── main.py
├── pyproject.toml
├── Dockerfile
├── .env                 # not included in repo
├── tools/
│   ├── web_scraper.py
│   ├── code_generate_and_run.py
│   ├── download_file.py
│   ├── send_request.py
│   └── add_dependencies.py
└── README.md
```

---

## 📦 **Installation**

### **Prerequisites**
- Python **3.12+**
- Git
- `uv` (recommended)

---

### **1. Clone the Repository**

```bash
git clone git@github.com:jhapiyush44/LLM-Analysis-Project.git
cd LLM-Analysis-Project
```

---

### **2. Install Dependencies**

#### ✔ Recommended: Using `uv`

```bash
pip install uv
uv sync
uv run playwright install chromium
uv run main.py
```

Server starts at:

```
http://0.0.0.0:7860
```

#### ✔ Using pip

```bash
python -m venv venv
.\venv\Scripts\activate
pip install -e .
playwright install chromium
python main.py
```

---

## ⚙️ **Configuration**

Create a `.env` file:

```env
EMAIL=your.email@example.com
SECRET=your_secret_string
GOOGLE_API_KEY=your_gemini_api_key_here
```

Generate a Gemini API key:  
https://aistudio.google.com/app/apikey

---

## 🚀 **Usage**

Start the server:

```bash
uv run main.py
```

Test:

```bash
curl -X POST http://localhost:7860/solve \
  -H "Content-Type: application/json" \
  -d '{
    "email": "your.email@example.com",
    "secret": "your_secret_string",
    "url": "https://tds-llm-analysis.s-anand.net/demo"
  }'
```

Expected:

```json
{"status": "ok"}
```

---

## 🌐 **API Endpoints**

### **POST /solve**
Starts the quiz-solving agent.

### **GET /healthz**
Health check.

---

## 🛠️ **Tools & Capabilities**

### **1. Web Scraper (`get_rendered_html`)**
- JS-rendered pages  
- Playwright-based browser automation  

### **2. File Downloader**
- PDFs, CSVs, images  

### **3. Code Executor (`run_code`)**
- Executes Python code in an isolated environment  
- Returns stdout + stderr  

### **4. POST Request Tool**
- Submits answers  
- Auto error-handling  

### **5. Dependency Installer**
- Installs packages dynamically using `uv add`  

---

## 🐳 **Docker Deployment**

Build:

```bash
docker build -t llm-analysis-agent .
```

Run:

```bash
docker run -p 7860:7860 \
  -e EMAIL="your.email@example.com" \
  -e SECRET="your_secret_string" \
  -e GOOGLE_API_KEY="your_api_key" \
  llm-analysis-agent
```

Deploy to HuggingFace Spaces → push this repo.

---

## 🧠 **How It Works**

### **Agent Loop**

```
1. FastAPI receives the quiz URL
2. Agent loads instructions
3. Chooses the correct tool
4. Scrapes / downloads / executes / analyzes
5. Submits the answer
6. Extracts next quiz URL
7. Repeats until END
```

### **State Handling**
- LangGraph stores full message history  
- Recursion limit = 200  

---

## 📄 **License**

MIT License.  
See `LICENSE`.

---

### **Author**
**Piyush Jha**

---