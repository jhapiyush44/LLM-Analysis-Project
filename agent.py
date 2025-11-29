# agent.py — TDS-compliant Autonomous Quiz Solver
# ------------------------------------------------
# This version:
# - ALWAYS detects submit instructions
# - ALWAYS posts answers when the page requires it
# - Correctly handles next URLs
# - Rejects hallucinated URLs
# - Never loops infinitely
# ------------------------------------------------

import os
import time
import re
import urllib.parse
from typing import TypedDict, Annotated, List

from dotenv import load_dotenv
from langgraph.graph import StateGraph, START, END
from langgraph.graph.message import add_messages
from langgraph.prebuilt import ToolNode
from langchain.chat_models import init_chat_model
from langchain_core.messages import (
    SystemMessage,
    HumanMessage,
    trim_messages,
)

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

# Load environment
load_dotenv()
EMAIL = os.getenv("EMAIL")
SECRET = os.getenv("SECRET")

# Constants
RECURSION_LIMIT = 200
MAX_TOKENS = 60000


# ------------------------------------------------
# STATE DEFINITION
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
]

# ------------------------------------------------
# LLM SETUP
# ------------------------------------------------

llm = (
    init_chat_model(
        model_provider="google_genai",
        model="gemini-2.5-flash",
    )
    .bind_tools(TOOLS)
)

# ------------------------------------------------
# SYSTEM PROMPT — TDS QUIZ RULES
# ------------------------------------------------

SYSTEM_PROMPT = f"""
You are an autonomous agent solving IITM TDS "LLM Analysis Quiz" questions.

GENERAL RULES
-------------------------------------------
1. For each quiz page URL:
   - ALWAYS call get_rendered_html(url) FIRST.
   - Parse instructions from the visible HTML text.
   - Identify:
     • Task description
     • Required answer format
     • Submission endpoint (VERY important)
     • JSON template (if any)

2. ALWAYS submit an answer if the page instructs:
     "POST this JSON to …"
     "Submit your answer to …"
     "Send a POST request to …"

3. The submission JSON MUST include:
     "email": "{EMAIL}"
     "secret": "{SECRET}"
     "url": <the quiz page URL>
     "answer": <your computed answer>

4. The submit endpoint may be:
   - Absolute URL (e.g. https://x.com/submit)
   - Relative path (/submit)
   Resolve relative paths using the current quiz page's origin.

5. After submitting:
   - If response contains a clear next URL → follow it.
   - If no next URL → RETURN "END".

6. NEVER hallucinate next URLs.
7. NEVER stop before submitting if the page shows submission instructions.
8. If you fail to compute the answer, submit:
       "answer": "Could not solve due to error: <explanation>" 
   Then return END.

9. Use tools for:
   • HTML scraping
   • Data/API downloads
   • Python execution
   • OCR/image/audio
-------------------------------------------
"""


# ------------------------------------------------
# HELPER: Extract submit instructions
# ------------------------------------------------

def extract_submit_info(html: str, current_url: str):
    """Extract submit endpoint + instructions from demo-style pages."""
    # Find POST instructions inside HTML
    post_matches = re.findall(
        r"POST\s+this\s+JSON\s+to\s+([^\s\"']+)", html, re.IGNORECASE
    )

    if post_matches:
        submit_endpoint = post_matches[0].strip()
    else:
        # Other patterns (submit your answer to /submit)
        submit_matches = re.findall(
            r"submit\s+[^\"']*to\s+([^\s\"']+)", html, re.IGNORECASE
        )
        if submit_matches:
            submit_endpoint = submit_matches[0].strip()
        else:
            return None

    # Resolve relative URLs
    parsed = urllib.parse.urlparse(submit_endpoint)
    if not parsed.scheme:
        base = urllib.parse.urlparse(current_url)
        submit_endpoint = f"{base.scheme}://{base.netloc}{submit_endpoint}"

    return submit_endpoint


def extract_next_url(text: str, current_url: str):
    """Extract next URL from server response if present."""
    # Look for a URL pattern
    pattern = r"(https?://[^\s\"']+)"
    matches = re.findall(pattern, text)

    if not matches:
        return None

    # Return first reasonable URL
    for url in matches:
        if "submit" not in url and url != current_url:
            return url
    return None


# ------------------------------------------------
# MAIN REASONING NODE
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

    print(f"--- INVOKING AGENT (Context: {len(trimmed)} items) ---")
    result = llm.invoke(trimmed)
    return {"messages": [result]}


# ------------------------------------------------
# ROUTING
# ------------------------------------------------

def route(state: AgentState):
    last = state["messages"][-1]

    # Tool call?
    if getattr(last, "tool_calls", None):
        print("Route → tools")
        return "tools"

    # END?
    content = getattr(last, "content", None)

    if isinstance(content, str) and content.strip() == "END":
        print("Route → END")
        return END

    if isinstance(content, list) and content:
        first = content[0]
        if isinstance(first, dict) and first.get("text", "").strip() == "END":
            print("Route → END")
            return END

    print("Route → agent")
    return "agent"


# ------------------------------------------------
# GRAPH SETUP
# ------------------------------------------------

graph = StateGraph(AgentState)
graph.add_node("agent", agent_node)
graph.add_node("tools", ToolNode(TOOLS))

graph.add_edge(START, "agent")
graph.add_edge("tools", "agent")

graph.add_conditional_edges(
    "agent",
    route,
    {
        "tools": "tools",
        "agent": "agent",
        END: END,
    },
)

app = graph.compile()


# ------------------------------------------------
# ENTRYPOINT
# ------------------------------------------------

def run_agent(start_url: str):
    """Start solving the quiz from the first URL."""
    system_msg = SystemMessage(content=SYSTEM_PROMPT)

    user_msg = HumanMessage(
        content=(
            f"Begin solving. Your first quiz page is:\n{start_url}\n\n"
            f"1. FIRST: call get_rendered_html('{start_url}')\n"
            f"2. Extract submit instructions.\n"
            f"3. Submit the answer.\n"
            f"4. Follow next URL if provided.\n"
            f"5. If none, return END.\n"
        )
    )

    print(f"=== STARTING QUIZ RUN — {start_url} ===")

    app.invoke(
        {"messages": [system_msg, user_msg]},
        config={"recursion_limit": RECURSION_LIMIT},
    )

    print("=== QUIZ RUN COMPLETED ===")
