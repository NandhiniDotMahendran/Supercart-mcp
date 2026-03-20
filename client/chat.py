from dotenv import load_dotenv
load_dotenv()

import asyncio
import os
import json
from groq import Groq
from mcp.client.sse import sse_client
from mcp import ClientSession
import re

def clean_response(text: str) -> str:
    """Remove any leaked function call syntax from LLM response"""
    # Remove <function=...>...</function> patterns
    text = re.sub(r'<function=\w+>.*?</function>', '', text, flags=re.DOTALL)
    # Remove any trailing whitespace/newlines left behind
    text = text.strip()
    return text

# Why: Groq client initialized once globally — no need to recreate per request
groq_client = Groq(api_key=os.getenv("GROQ_API_KEY"))

async def get_mcp_tools(session: ClientSession):
    tools = await session.list_tools()
    return [
        {
            "type": "function",
            "function": {
                "name": tool.name,
                "description": tool.description,
                "parameters": tool.inputSchema if tool.inputSchema.get("properties") else {
                    "type": "object",
                    "properties": {},
                    "required": []
                }
            }
        }
        for tool in tools.tools
    ]

async def execute_tool(session: ClientSession, tool_name: str, tool_input: dict):
    """
    Why: Actually call the MCP server tool and return result.
    This is the bridge between LLM decision and actual data fetching.
    """
    result = await session.call_tool(tool_name, tool_input)
    return result.content[0].text

async def chat(user_message: str, session: ClientSession, history: list):
    print(f"\n👤 User: {user_message}")

    tools = await get_mcp_tools(session)

    system = {
        "role": "system",
        "content": (
            "You are SmartCart, a helpful shopping assistant for a Dubai e-commerce platform. "
            "Prices are in AED. Always use tools to fetch real data. "
            "IMPORTANT: After getting tool results, respond ONLY with plain friendly text. "
            "NEVER include <function>, JSON, or code in your final response to the user. "
            "If you have the data, just describe it naturally in sentences."
        )
    }

    # Why: Append new user message to history so LLM has full context
    history.append({"role": "user", "content": user_message})

    messages = [system] + history

    response = groq_client.chat.completions.create(
        model="llama-3.1-8b-instant",
        messages=messages,
        tools=tools,
        tool_choice="auto",
        max_tokens=500
    )

    while response.choices[0].finish_reason == "tool_calls":
        tool_calls = response.choices[0].message.tool_calls
        messages.append(response.choices[0].message)
        history.append(response.choices[0].message)

        for tc in tool_calls:
            tool_name = tc.function.name
            tool_input = json.loads(tc.function.arguments)
            print(f"  🔧 Tool: {tool_name} | Input: {tool_input}")
            result = await execute_tool(session, tool_name, tool_input)

            tool_msg = {
                "role": "tool",
                "tool_call_id": tc.id,
                "content": result
            }
            messages.append(tool_msg)
            history.append(tool_msg)

        response = groq_client.chat.completions.create(
            model="llama-3.1-8b-instant",
            messages=messages,
            tools=tools,
            tool_choice="auto",
            max_tokens=500
        )

    final = response.choices[0].message.content
    final = clean_response(final)
    # Why: Add assistant response to history for next turn context
    history.append({"role": "assistant", "content": final})
    print(f"\n🤖 SmartCart: {final}")
async def main():
    async with sse_client(
        "http://127.0.0.1:8000/sse",
        timeout=60,          # Why: Keep connection alive longer
        sse_read_timeout=60  # Why: Prevent SSE read timeout between messages
    ) as (read, write):
        async with ClientSession(read, write) as session:
            await session.initialize()
            print("🛒 SmartCart Ready! (type 'quit' to exit)\n")

            conversation_history = []

            while True:
                try:
                    user_input = input("👤 You: ").strip()
                    if user_input.lower() == "quit":
                        break
                    await chat(user_input, session, conversation_history)
                except Exception as e:
                    print(f"⚠️ Error: {e}\n")

if __name__ == "__main__":
    asyncio.run(main())