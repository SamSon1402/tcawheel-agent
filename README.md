# TCAWheel-Agent

An agent that runs the **weekly pre-trade venue review** automatically: it reads
live TCA across routing venues, finds where realised cost is drifting, and
proposes the exact SOR allocation and parameter changes — with its reasoning
exposed, not hidden in a black box.

It is built around three layers:

```
            ┌──────────────────────────────────────────────┐
            │  agent.py     LLM tool-calling review loop     │
            │               (analyse → propose → explain)    │
            └───────────────────────┬──────────────────────┘
                                    │ MCP (FastMCP)
            ┌───────────────────────▼──────────────────────┐
            │  mcp_server.py    get_venue_stats             │
            │                   get_execution_history        │
            │                   detect_slippage_drift        │
            │                   propose_param_change         │
            └───────────────────────┬──────────────────────┘
                                    │
            ┌───────────────────────▼──────────────────────┐
            │  data/    TCA + execution store (Unity bus)    │
            │  analytics/  slippage drift, allocation solver │
            └──────────────────────────────────────────────┘
```

The MCP server is the contract. The agent never touches raw data directly — it
calls tools, exactly like Quod's Unity layer exposes normalised data to any
downstream consumer. That keeps the trading logic auditable and the agent
swappable.

## Why this shape

- **Auditable, not black-box.** Every recommendation traces back to a tool call
  and a numeric driver (e.g. `slippage_wow = +1.7 bps, z = 2.4`). Traders can see
  *why*, which is a hard requirement for best-execution governance.
- **Allocation is a real optimisation**, not a heuristic — minimise expected
  implementation shortfall subject to `sum(w)=1`, per-venue caps, and a minimum
  venue count (see `analytics/allocation.py`).
- **Drift detection is statistical** — EWMA baseline + z-score on week-over-week
  slippage, so the agent flags genuine regime change, not noise
  (`analytics/slippage.py`).

## Quick start

```bash
make install          # poetry install
cp .env.example .env  # add ANTHROPIC_API_KEY

make mcp              # run the MCP server (FastMCP, stdio or SSE)
make review           # run a full weekly review against the demo store
make test             # pytest

# or containerised
docker compose up
```

## Status

Reference skeleton. The analytics and MCP/agent wiring are real; the data layer
(`data/tca_store.py`) ships with a synthetic store and a documented interface
where the real Unity/Kafka feed plugs in. Marked `# INTEGRATION:` throughout.
