import os
import logging

from collection_tools import (
    get_customer_info,
    list_defaulted_customers,
    call_customer_by_name,
    get_customers_to_call,
)

from google.adk.agents import Agent
from google.adk.models.lite_llm import LiteLlm

# -------------------------------------------------------------------
# Logging Setup
# -------------------------------------------------------------------
logging.basicConfig(
    level=logging.DEBUG,  # switched to DEBUG for deeper tracing
    format="%(asctime)s - %(levelname)s - %(message)s"
)
logger = logging.getLogger(__name__)

# -------------------------------------------------------------------
# Debug Hook
# -------------------------------------------------------------------
def tool_selection_hook(event):
    """Custom logger for tool selection events."""
    if getattr(event, "actions", None):
        actions = event.actions

        # If state change involves tool selection
        if getattr(actions, "state_delta", None):
            logger.debug(f"🛠 Tool state delta: {actions.state_delta}")

        # If tool execution artifact updates
        if getattr(actions, "artifact_delta", None):
            logger.debug(f"📦 Tool artifact update: {actions.artifact_delta}")

    # Also log reasoning-like outputs (content with 'thought' or 'explanation')
    if getattr(event, "content", None):
        parts = event.content.get("parts", [])
        for part in parts:
            if "reason" in part.get("text", "").lower() or "because" in part.get("text", "").lower():
                logger.debug(f"🤔 Agent reasoning: {part.get('text')}")


# -------------------------------------------------------------------
# Root Agent Definition
# -------------------------------------------------------------------
root_agent = Agent(
    name="loan_process_agent",
    model=LiteLlm(model="openai/gpt-4o", temperature=0.2),
    description="Agent to assist with personal loans and retrieving customer records.",
    instruction=(
        """
        You are a **Personal Loan Assistant Agent**.

        - Always prefer calling a tool if one is available for the request.
        - Use the tool outputs directly in your answers without altering them.
        - When you select a tool, also explain briefly *why* you chose it (reasoning).
        - Never invent or hallucinate customer data. If the data is missing, say so.
        - Respect customer timezone and call-window metadata when suggesting call times.
        - Keep answers concise and professional.
        """
    ),
    tools=[
        get_customer_info,
        list_defaulted_customers,
        call_customer_by_name,
        get_customers_to_call,
    ],
)

# 🔍 Debug: log tool registration
for tool in root_agent.tools:
    try:
        logger.info(f"Tool registered: {tool.name} -> {tool.description}")
    except AttributeError:
        # fallback in case it's a plain function
        logger.info(f"Tool registered: {getattr(tool, '__name__', str(tool))}")

