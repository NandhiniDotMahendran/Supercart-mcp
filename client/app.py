from dotenv import load_dotenv
load_dotenv()

import streamlit as st
import asyncio
import os
import json
import re
from groq import Groq
from mcp.client.sse import sse_client
from mcp import ClientSession

# ── Page Config ────────────────────────────────────────────
st.set_page_config(
    page_title="SmartCart — Dubai Shopping Assistant",
    page_icon="🛒",
    layout="wide"
)

# ── Styling ────────────────────────────────────────────────
st.markdown("""
<style>
    .main { background-color: #f0f4f8; }
    .chat-msg-user {
        background: #0066cc; color: white;
        padding: 12px 16px; border-radius: 18px 18px 4px 18px;
        margin: 8px 0; max-width: 70%; float: right; clear: both;
        font-size: 15px;
    }
    .chat-msg-bot {
        background: white; color: #1a1a1a;
        padding: 12px 16px; border-radius: 18px 18px 18px 4px;
        margin: 8px 0; max-width: 70%; float: left; clear: both;
        box-shadow: 0 1px 4px rgba(0,0,0,0.1); font-size: 15px;
    }
    .clearfix { clear: both; }
    .tool-badge {
        background: #e8f4e8; color: #2d7a2d;
        padding: 3px 10px; border-radius: 10px;
        font-size: 12px; margin: 2px;
        display: inline-block;
    }
    .error-msg {
        background: #fff0f0; color: #cc0000;
        padding: 10px 14px; border-radius: 10px;
        border-left: 4px solid #cc0000;
        font-size: 14px;
    }
    .status-bar {
        background: #fffbe6; color: #7a6000;
        padding: 6px 12px; border-radius: 8px;
        font-size: 13px; margin: 4px 0;
    }
</style>
""", unsafe_allow_html=True)

groq_client = Groq(api_key=os.getenv("GROQ_API_KEY"))

# ── Helpers ─────────────────────────────────────────────────

def clean_response(text: str) -> str:
    """Polish 1 — Strip any leaked function syntax from LLM output"""
    text = re.sub(r'<function=\w+>.*?</function>', '', text, flags=re.DOTALL)
    text = re.sub(r'\{.*?\}', '', text, flags=re.DOTALL)
    return text.strip()

async def get_mcp_tools(session):
    tools = await session.list_tools()
    return [
        {
            "type": "function",
            "function": {
                "name": tool.name,
                "description": tool.description,
                "parameters": tool.inputSchema if tool.inputSchema.get("properties") else {
                    "type": "object", "properties": {}, "required": []
                }
            }
        }
        for tool in tools.tools
    ]

async def execute_tool(session, tool_name, tool_input):
    """Polish 1 — Wrap tool execution in try/except, never crash"""
    try:
        result = await session.call_tool(tool_name, tool_input)
        return result.content[0].text
    except Exception as e:
        return json.dumps({"error": f"Tool {tool_name} failed: {str(e)}"})

async def chat_with_mcp(user_message: str, history: list, status_callback) -> tuple[str, list]:
    """Polish 1 + 2 — Error handling + live status updates"""
    try:
        MCP_URL = os.getenv("MCP_SERVER_URL", "http://127.0.0.1:8000/sse")
        async with sse_client(MCP_URL, timeout=60, sse_read_timeout=60) as (read, write):
        
        
            async with ClientSession(read, write) as session:
                await session.initialize()
                tools = await get_mcp_tools(session)

                system = {
                    "role": "system",
                    "content": (
                        "You are SmartCart, a helpful shopping assistant for a Dubai e-commerce platform. "
                        "Prices are in AED. Always use tools to fetch real data. "
                        "IMPORTANT: After getting tool results, respond ONLY with plain friendly text. "
                        "NEVER include <function>, JSON, or code in your final response. "
                        "Describe products naturally in sentences."
                    )
                }

                history.append({"role": "user", "content": user_message})
                messages = [system] + history

                # Polish 2 — Show thinking status
                status_callback("🧠 SmartCart is thinking...")

                response = groq_client.chat.completions.create(
                    model="llama-3.1-8b-instant",
                    messages=messages,
                    tools=tools,
                    tool_choice="auto",
                    max_tokens=500
                )

                tools_used = []

                while response.choices[0].finish_reason == "tool_calls":
                    tool_calls = response.choices[0].message.tool_calls
                    messages.append(response.choices[0].message)
                    history.append(response.choices[0].message)

                    for tc in tool_calls:
                        tool_name = tc.function.name
                        tool_input = json.loads(tc.function.arguments)
                        tool_label = list(tool_input.values())[0] if tool_input else ""
                        tools_used.append(f"{tool_name}({tool_label})")

                        # Polish 2 — Show which tool is running
                        status_callback(f"🔧 Fetching data via `{tool_name}`...")

                        result = await execute_tool(session, tool_name, tool_input)
                        tool_msg = {"role": "tool", "tool_call_id": tc.id, "content": result}
                        messages.append(tool_msg)
                        history.append(tool_msg)

                    status_callback("✍️ Preparing your response...")

                    response = groq_client.chat.completions.create(
                        model="llama-3.1-8b-instant",
                        messages=messages,
                        tools=tools,
                        tool_choice="auto",
                        max_tokens=500
                    )

                final = clean_response(response.choices[0].message.content)
                history.append({"role": "assistant", "content": final})
                return final, tools_used

    except ConnectionError:
        # Polish 1 — Friendly error, never show raw exception
        return "⚠️ Cannot connect to SmartCart server. Please make sure the server is running.", []
    except Exception as e:
        return f"⚠️ Something went wrong. Please try again.", []

def run_chat(user_message, history, status_callback):
    return asyncio.run(chat_with_mcp(user_message, history, status_callback))

# ── UI Layout ───────────────────────────────────────────────

st.title("🛒 SmartCart")
st.caption("AI-Powered Shopping Assistant — Dubai | MCP + LLaMA 3.1 + Semantic Search")

# Initialize session state
if "messages" not in st.session_state:
    st.session_state.messages = []
if "mcp_history" not in st.session_state:
    st.session_state.mcp_history = []

# ── Sidebar ─────────────────────────────────────────────────
with st.sidebar:
    st.image("https://upload.wikimedia.org/wikipedia/commons/thumb/a/a9/Amazon_logo.svg/320px-Amazon_logo.svg.png", width=80)
    st.header("SmartCart Assistant")
    st.markdown("**Built with:**")
    st.markdown("- 🔗 Model Context Protocol (MCP)")
    st.markdown("- 🦙 LLaMA 3.1 8B via Groq")
    st.markdown("- 🔍 Semantic Search (MiniLM)")
    st.markdown("- ⚡ FastMCP + SSE Transport")
    st.divider()

    st.markdown("**💡 Try asking:**")
    suggestions = [
        "Gift for my teenage son",
        "Products under 500 AED",
        "Track order ORD-001",
        "Deliver to Dubai Marina?",
        "Best skincare for my sister",
        "Show me gaming deals",
    ]
    for s in suggestions:
        if st.button(s, use_container_width=True):
            st.session_state["quick_input"] = s

    st.divider()
    st.markdown(f"**💬 Messages:** {len([m for m in st.session_state.messages if m['role'] == 'user'])}")
    if st.button("🗑️ Clear Chat", use_container_width=True):
        st.session_state.messages = []
        st.session_state.mcp_history = []
        st.rerun()

# ── Chat Display ─────────────────────────────────────────────
chat_container = st.container()
with chat_container:
    for msg in st.session_state.messages:
        if msg["role"] == "user":
            st.markdown(
                f'<div class="chat-msg-user">{msg["content"]}</div><div class="clearfix"></div>',
                unsafe_allow_html=True
            )
        elif msg["role"] == "assistant":
            st.markdown(
                f'<div class="chat-msg-bot">🤖 {msg["content"]}</div><div class="clearfix"></div>',
                unsafe_allow_html=True
            )
            # Polish 2 — Show which tools were used under each response
            if msg.get("tools"):
                tools_html = " ".join([f'<span class="tool-badge">🔧 {t}</span>' for t in msg["tools"]])
                st.markdown(tools_html, unsafe_allow_html=True)

# ── Input ────────────────────────────────────────────────────
user_input = st.chat_input("Ask me about products, deals, orders, or delivery...")

# Handle sidebar quick buttons
if "quick_input" in st.session_state:
    user_input = st.session_state.pop("quick_input")

if user_input:
    st.session_state.messages.append({"role": "user", "content": user_input})

    # Polish 2 — Live status placeholder
    status_placeholder = st.empty()

    def update_status(msg):
        status_placeholder.markdown(f'<div class="status-bar">{msg}</div>', unsafe_allow_html=True)

    response, tools_used = run_chat(user_input, st.session_state.mcp_history, update_status)

    # Clear status after response
    status_placeholder.empty()

    st.session_state.messages.append({
        "role": "assistant",
        "content": response,
        "tools": tools_used
    })
    st.rerun()