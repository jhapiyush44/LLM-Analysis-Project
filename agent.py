# agent.py — TDS-compliant Autonomous Quiz Solver (FINAL)
# ------------------------------------------------------

import os
import re
import urllib.parse
from typing import TypedDict, Annotated, List

from dotenv import load_dotenv
from bs4 import BeautifulSoup

from langgraph.graph import StateGraph, START, END
from langgraph.graph.message import add_messages
from langgraph.prebuilt import ToolNode

from langchain.chat_models import init_chat_model
from langchain_core.messages import (
    SystemMessage,
    HumanMessage,
    ToolMessage,
    trim_messages,
)

from utils.csv_solver import solve_csv_task

from tools import (
    get_rendered_html,
    download_file,
    post_request,
    run_code,
    add_dependencies,
    ocr_image_tool,
    transcribe_audio,
    encode_image_to_base64,
)

from tools.pdf_text_extractor import extract_pdf_text


# ------------------------------------------------
# ENV
# ------------------------------------------------
load_dotenv()
EMAIL = os.getenv("EMAIL")
SECRET = os.getenv("SECRET")

MAX_TOKENS = 60000
RECURSION_LIMIT = 200


# ------------------------------------------------
# STATE
# ------------------------------------------------
class AgentState(TypedDict):
    messages: Annotated[List, add_messages]


TOOLS = [
    get_rendered_html,
    download_file,
    post_request,
    run_code,
    add_dependencies,
    ocr_image_tool,
    transcribe_audio,
    encode_image_to_base64,
    extract_pdf_text,
]


# ------------------------------------------------
# LLM
# ------------------------------------------------
llm = (
    init_chat_model(
        model_provider="google_genai",
        model="gemini-2.5-flash",
    )
    .bind_tools(TOOLS)
)


# ------------------------------------------------
# SYSTEM PROMPT
# ------------------------------------------------
SYSTEM_PROMPT = """
You are an autonomous agent solving IITM TDS LLM Analysis Quiz.

Hard Rules:
- ALWAYS fetch HTML before answering
- NEVER hallucinate URLs
- ALWAYS follow the next URL returned by submit
- CSV / JSON / numeric tasks MUST be exact
- CSV tasks are deterministic: DO NOT GUESS, DO NOT USE LLM

Submission payload must include:
email, secret, url, answer
"""


# ------------------------------------------------
# HELPERS
# ------------------------------------------------
def extract_submit_url(html: str, current_url: str) -> str | None:
    soup = BeautifulSoup(html, "html.parser")

    # Explicit submit link
    link = soup.find("a", href=lambda x: x and "submit" in x.lower())
    if link:
        return urllib.parse.urljoin(current_url, link["href"])

    # Regex fallback
    m = re.search(r"(https?://[^\s\"']+/submit)", html)
    if m:
        return m.group(1)

    return None


def is_csv_page(html: str) -> bool:
    soup = BeautifulSoup(html, "html.parser")
    return bool(
        soup.find("table")
        or soup.find("pre")
        or soup.find("a", href=lambda x: x and x.lower().endswith(".csv"))
    )


# ------------------------------------------------
# AGENT NODE
# ------------------------------------------------
def agent_node(state: AgentState) -> AgentState:
    messages = state["messages"]

    trimmed = trim_messages(
        messages=messages,
        max_tokens=MAX_TOKENS,
        strategy="last",
        include_system=True,
        start_on="human",
        token_counter=llm,
    )

    if not any(isinstance(m, HumanMessage) for m in trimmed):
        trimmed.append(HumanMessage(content="Continue."))

    last_msg = trimmed[-1]

    # ------------------------------------------------
    # HARD CSV INTERCEPT (NO LLM ALLOWED)
    # ------------------------------------------------
    if isinstance(last_msg.content, dict):
        html = last_msg.content.get("html")
        url = last_msg.content.get("url")

        if html and url and is_csv_page(html):
            submit_url = extract_submit_url(html, url)
            if not submit_url:
                raise RuntimeError("Submit URL not found on CSV page")

            answer = solve_csv_task(html, url)

            return {
                "messages": [
                    ToolMessage(
                        name="post_request",
                        content={
                            "url": submit_url,
                            "json": {
                                "email": EMAIL,
                                "secret": SECRET,
                                "url": url,
                                "answer": answer,
                            },
                        },
                    )
                ]
            }

    # ------------------------------------------------
    # NORMAL LLM FLOW
    # ------------------------------------------------
    result = llm.invoke(trimmed)
    return {"messages": [result]}


# ------------------------------------------------
# ROUTING
# ------------------------------------------------
def route(state: AgentState):
    last = state["messages"][-1]

    if getattr(last, "tool_calls", None):
        return "tools"

    content = getattr(last, "content", "")
    if isinstance(content, str) and content.strip() == "END":
        return END

    return "agent"


# ------------------------------------------------
# GRAPH
# ------------------------------------------------
graph = StateGraph(AgentState)

graph.add_node("agent", agent_node)
graph.add_node("tools", ToolNode(TOOLS))

graph.add_edge(START, "agent")
graph.add_edge("tools", "agent")

graph.add_conditional_edges(
    "agent",
    route,
    {"tools": "tools", "agent": "agent", END: END},
)

app = graph.compile()


# ------------------------------------------------
# ENTRYPOINT
# ------------------------------------------------
def run_agent(start_url: str):
    system = SystemMessage(content=SYSTEM_PROMPT)
    user = HumanMessage(
        content=f"Start solving from {start_url}. Fetch HTML first."
    )

    print(f"=== STARTING QUIZ RUN — {start_url} ===")

    app.invoke(
        {"messages": [system, user]},
        config={"recursion_limit": RECURSION_LIMIT},
    )

    print("=== QUIZ RUN COMPLETED ===")
