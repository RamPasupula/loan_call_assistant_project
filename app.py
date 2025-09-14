import asyncio
import logging
import threading
from datetime import datetime

from fastapi import FastAPI
from pydantic import BaseModel
from typing import List, Optional

import gradio as gr
import uvicorn
from dotenv import load_dotenv

from run_agent_chat import init_agent, ask_agent

# -------------------------------------------------------------------
# Setup
# -------------------------------------------------------------------
load_dotenv()

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger("collections_caller")

app = FastAPI(title="Collections Caller with Agent")

# -------------------------------------------------------------------
# Data Models
# -------------------------------------------------------------------
class CallResult(BaseModel):
    to: str
    sid: Optional[str] = None
    status: Optional[str] = None
    error: Optional[str] = None


class RunCallsResponse(BaseModel):
    called: int
    results: List[CallResult]


class ChatRequest(BaseModel):
    query: str


class ChatResponse(BaseModel):
    response: str


# -------------------------------------------------------------------
# Startup Event (initialize agent once)
# -------------------------------------------------------------------
@app.on_event("startup")
async def startup_event():
    logger.info("Starting up and initializing agent...")
    await init_agent()
    logger.info("✅ Agent initialized.")


# -------------------------------------------------------------------
# REST API Endpoint
# -------------------------------------------------------------------
@app.post("/chat", response_model=ChatResponse)
async def chat(request: ChatRequest):
    logger.info(f"Chat query received: {request.query}")
    answer = await ask_agent(request.query)
    logger.info("Chat response sent.")
    return ChatResponse(response=answer)


# -------------------------------------------------------------------
# Gradio UI
# -------------------------------------------------------------------
css = """
footer { display: none !important; }
#twilio_summary {
    max-height: 200px;
    overflow-y: auto;
    white-space: pre-wrap;
    border: 1px solid #ccc;
    padding: 8px;
}
.qa-pairs .table-wrap {
    min-height: 250px;
    max-height: 170px;
}
"""

async def gradio_chat_fn(message, history):
    logger.info(f"Gradio interactive chat: {message}")
    return await ask_agent(message)

with gr.Blocks(title="Collections Caller", analytics_enabled=False, css=css) as demo:
    with gr.Tabs():
        with gr.TabItem("Chat"):
            gr.ChatInterface(
                fn=gradio_chat_fn,
                title="AI Collections Agent",
                description="Chat live with the AI agent."
            )


# -------------------------------------------------------------------
# Run both FastAPI + Gradio
# -------------------------------------------------------------------
def run_fastapi():
    uvicorn.run(app, host="0.0.0.0", port=8000)

if __name__ == "__main__":
    threading.Thread(target=run_fastapi, daemon=True).start()
    demo.launch(server_name="0.0.0.0", server_port=7860)
