"""The review agent: an LLM tool-calling loop over the MCP toolset.

The agent plans, calls MCP tools, and returns a ReviewResult. We keep the loop
explicit (rather than hiding it in a framework) so the tool-call trace is
inspectable — which is exactly what a best-execution audit needs.
"""
from __future__ import annotations

import json

import anthropic

from tcawheel.config import settings
from tcawheel.mcp_server import (
    detect_slippage_drift,
    get_execution_history,
    get_venue_stats,
    propose_param_change,
)
from tcawheel.models import (
    Allocation,
    ParamChange,
    ReviewResult,
    SlippageDrift,
)
from tcawheel.prompts.review import REVIEW_SYSTEM_PROMPT

# Local dispatch table mirroring the MCP tools. In a remote deployment the agent
# would discover these over the MCP transport instead of importing them.
_TOOLS = {
    "get_venue_stats": get_venue_stats,
    "get_execution_history": get_execution_history,
    "detect_slippage_drift": detect_slippage_drift,
    "propose_param_change": propose_param_change,
}

_TOOL_SCHEMA = [
    {"name": "get_venue_stats", "description": "Rolling TCA per venue.",
     "input_schema": {"type": "object", "properties": {"window_days": {"type": "integer"}}}},
    {"name": "get_execution_history", "description": "Daily slippage series for a venue.",
     "input_schema": {"type": "object", "properties": {"venue": {"type": "string"}},
                      "required": ["venue"]}},
    {"name": "detect_slippage_drift", "description": "Flag adverse WoW drift for a venue.",
     "input_schema": {"type": "object", "properties": {"venue": {"type": "string"}},
                      "required": ["venue"]}},
    {"name": "propose_param_change", "description": "Solve reallocation; return changes + saving.",
     "input_schema": {"type": "object", "properties": {"strategy": {"type": "string"}}}},
]


def run_weekly_review(strategy: str = "EU_lowtouch_wheel") -> ReviewResult:
    """Drive the agent through a full review and assemble a typed result."""
    client = anthropic.Anthropic(api_key=settings.anthropic_api_key)
    messages: list[dict] = [
        {"role": "user", "content": f"Run the weekly venue review for strategy {strategy}."}
    ]
    proposal_payload: dict | None = None

    # Tool-use loop: let the model call tools until it produces a final narrative.
    for _ in range(8):
        resp = client.messages.create(
            model=settings.model,
            max_tokens=1500,
            system=REVIEW_SYSTEM_PROMPT,
            tools=_TOOL_SCHEMA,
            messages=messages,
        )
        if resp.stop_reason != "tool_use":
            narrative = "".join(b.text for b in resp.content if b.type == "text")
            return _assemble(strategy, proposal_payload, narrative)

        messages.append({"role": "assistant", "content": resp.content})
        tool_results = []
        for block in resp.content:
            if block.type != "tool_use":
                continue
            result = _TOOLS[block.name](**block.input)
            if block.name == "propose_param_change":
                proposal_payload = result
            tool_results.append({
                "type": "tool_result",
                "tool_use_id": block.id,
                "content": json.dumps(result),
            })
        messages.append({"role": "user", "content": tool_results})

    raise RuntimeError("review did not converge within the tool-call budget")


def _assemble(strategy: str, payload: dict | None, narrative: str) -> ReviewResult:
    """Turn the proposal tool payload + final narrative into a ReviewResult."""
    if payload is None:
        raise RuntimeError("agent finished without calling propose_param_change")

    return ReviewResult(
        strategy=strategy,
        current=Allocation(**payload["current"]),
        proposed=Allocation(**payload["proposed"]),
        drifts=[SlippageDrift(**d) for d in payload.get("drifts", [])],
        changes=[ParamChange(**c) for c in payload["changes"]],
        projected_saving_bps=payload["projected_saving_bps"],
        narrative=narrative.strip(),
    )
