from fastapi import FastAPI
from typing import TypedDict, Literal
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import StreamingResponse

from langgraph.graph import StateGraph, END
from fake_data import get_weather_data, get_fake_coordinates

import json
import time

# -------------------
# MCP Server (FastAPI)
# -------------------
app = FastAPI()

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],  # local dev only
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# -------------------
# LangGraph State
# -------------------
class AgentState(TypedDict):
    query: Literal["weather", "coordinates"]
    result: dict

# -------------------
# Router Node
# -------------------
def router_node(state: AgentState):
    return state

# -------------------
# Tool Nodes
# -------------------
def weather_tool(state: AgentState):
    return {
        "query": state["query"],
        "result": get_weather_data()
    }

def coordinates_tool(state: AgentState):
    return {
        "query": state["query"],
        "result": get_fake_coordinates()
    }

# -------------------
# Formatter Node
# -------------------
def format_response(state: AgentState):
    query = state["query"]
    result = state["result"]

    if query == "weather":
        formatted = {
            "type": "weather",
            "summary": f"It is {result['condition']} today",
            "temperature_celsius": result["temperature"],
            "humidity_percent": result["humidity"],
        }

    elif query == "coordinates":
        formatted = {
            "type": "coordinates",
            "latitude": result["latitude"],
            "longitude": result["longitude"],
        }

    else:
        formatted = {"error": "Unknown query"}

    return {
        "query": query,
        "result": formatted
    }

# -------------------
# Build LangGraph
# -------------------
graph = StateGraph(AgentState)

graph.add_node("router", router_node)
graph.add_node("weather", weather_tool)
graph.add_node("coordinates", coordinates_tool)
graph.add_node("format", format_response)

graph.set_entry_point("router")

graph.add_conditional_edges(
    "router",
    lambda state: state["query"],
    {
        "weather": "weather",
        "coordinates": "coordinates",
    }
)

graph.add_edge("weather", "format")
graph.add_edge("coordinates", "format")
graph.add_edge("format", END)

# Compile ONCE
agent_executor = graph.compile()

# -------------------
# AG-UI Event Helper
# -------------------
def agui_event(event_type: str, payload: dict):
    return f"event: {event_type}\ndata: {json.dumps(payload)}\n\n"

# -------------------
# AG-UI Streaming Endpoint
# -------------------
@app.get("/events")
def agent_events(query: Literal["weather", "coordinates"]):
    def event_stream():
        # 1️⃣ Agent starts thinking
        yield agui_event(
            "thinking",
            {"message": "Analyzing your request..."}
        )
        time.sleep(1.2)  # 🧠 thinking delay

        # 2️⃣ Agent decides tool
        yield agui_event(
            "thinking",
            {"message": f"Selecting tool for '{query}'"}
        )
        time.sleep(0.8)

        # 3️⃣ Tool execution starts
        yield agui_event(
            "tool_call",
            {"tool": query, "status": "running"}
        )
        time.sleep(1.5)  # 🔧 tool execution delay

        # 4️⃣ Invoke LangGraph
        result = agent_executor.invoke({"query": query})

        # 5️⃣ Tool result
        yield agui_event(
            "tool_result",
            {
                "tool": query,
                "output": result["result"]
            }
        )
        time.sleep(0.7)  # ✨ formatting delay

        # 6️⃣ Final answer
        yield agui_event(
            "final",
            {
                "response": result["result"]
            }
        )

    return StreamingResponse(
        event_stream(),
        media_type="text/event-stream"
    )

# -------------------
# Run Server
# -------------------
if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=8000)
