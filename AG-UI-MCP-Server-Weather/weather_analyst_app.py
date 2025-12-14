import json
import time
from typing import TypedDict, Literal

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import StreamingResponse

from langgraph.graph import StateGraph, END

from fake_data import (
    get_coordinates,
    get_current_weather,
    get_forecast
)

# -------------------------------------------------
# FastAPI (MCP Server)
# -------------------------------------------------
app = FastAPI()

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],  # OK for local dev
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# -------------------------------------------------
# AG-UI SSE helper
# -------------------------------------------------
def agui_event(event_type: str, payload: dict):
    """
    Formats data according to SSE protocol.
    IMPORTANT: must end with \n\n
    """
    return f"event: {event_type}\ndata: {json.dumps(payload)}\n\n"


# -------------------------------------------------
# LangGraph State
# -------------------------------------------------
class AgentState(TypedDict):
    city: str
    intent: Literal["weather_analysis"]

    coordinates: dict | None
    current_weather: dict | None
    forecast: list | None

    analysis: dict | None
    risk_level: str | None
    recommendation: str | None


# -------------------------------------------------
# LangGraph Nodes
# -------------------------------------------------
def router(state: AgentState):
    return state


def get_coordinates_node(state: AgentState):
    coords = get_coordinates(state["city"])
    return {**state, "coordinates": coords}


def get_current_weather_node(state: AgentState):
    c = state["coordinates"]
    weather = get_current_weather(c["lat"], c["lon"])
    return {**state, "current_weather": weather}


def get_forecast_node(state: AgentState):
    c = state["coordinates"]
    forecast = get_forecast(c["lat"], c["lon"])
    return {**state, "forecast": forecast}


def analyze_weather_node(state: AgentState):
    w = state["current_weather"]

    analysis = {
        "hot": w["temperature"] > 30,
        "humid": w["humidity"] > 65,
        "rainy": w["condition"] == "Rain"
    }

    return {**state, "analysis": analysis}


def assess_risk_node(state: AgentState):
    a = state["analysis"]

    if a["rainy"] and a["humid"]:
        risk = "High"
    elif a["hot"]:
        risk = "Medium"
    else:
        risk = "Low"

    return {**state, "risk_level": risk}


def recommendation_node(state: AgentState):
    risk = state["risk_level"]

    if risk == "High":
        rec = "Carry an umbrella and avoid long outdoor activities."
    elif risk == "Medium":
        rec = "Stay hydrated and avoid peak afternoon sun."
    else:
        rec = "Weather looks comfortable."

    return {**state, "recommendation": rec}


def format_response_node(state: AgentState):
    return {
        "city": state["city"],
        "current_weather": state["current_weather"],
        "forecast": state["forecast"],
        "risk_level": state["risk_level"],
        "recommendation": state["recommendation"],
    }


# -------------------------------------------------
# Build LangGraph
# -------------------------------------------------
graph = StateGraph(AgentState)

graph.add_node("router", router)
graph.add_node("coords", get_coordinates_node)
graph.add_node("current", get_current_weather_node)
graph.add_node("forecast", get_forecast_node)
graph.add_node("analyze", analyze_weather_node)
graph.add_node("risk", assess_risk_node)
graph.add_node("recommend", recommendation_node)
graph.add_node("format", format_response_node)

graph.set_entry_point("router")

graph.add_edge("router", "coords")
graph.add_edge("coords", "current")
graph.add_edge("current", "forecast")
graph.add_edge("forecast", "analyze")
graph.add_edge("analyze", "risk")
graph.add_edge("risk", "recommend")
graph.add_edge("recommend", "format")
graph.add_edge("format", END)

agent_executor = graph.compile()

# -------------------------------------------------
# AG-UI Streaming Endpoint
# -------------------------------------------------
@app.get("/events")
def events(city: str):
    def stream():
        # 1. Thinking
        yield agui_event("thinking", {"msg": "Understanding your request"})
        time.sleep(1)

        # 2. Tool: coordinates
        yield agui_event("tool_call", {"tool": "get_coordinates"})
        time.sleep(1)

        # 3. Run agent
        result = agent_executor.invoke({
            "city": city,
            "intent": "weather_analysis",
            "coordinates": None,
            "current_weather": None,
            "forecast": None,
            "analysis": None,
            "risk_level": None,
            "recommendation": None,
        })

        # 4. Final result
        yield agui_event("final", result)

    return StreamingResponse(
        stream(),
        media_type="text/event-stream"
    )


# -------------------------------------------------
# Run locally
# -------------------------------------------------
if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=8000)