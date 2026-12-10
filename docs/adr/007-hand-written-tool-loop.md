# ADR 007: Hand-Written Tool-Calling Loop Over Agent Frameworks

## Status
Accepted

## Context
In Phase 5, Lens introduces an AI assistant (`POST /api/v1/agent/ask`) that answers user questions about stock trends and recent news by querying real database tools (`get_price_history`, `get_recent_news`, `run_safe_sql_query`) rather than guessing from model training weights.

We evaluated two ways to orchestrate the model and its tools:
1. **Agent Frameworks (e.g., LangChain, LangGraph, LlamaIndex):** Provide pre-built agent abstractions, memory helpers, and integrations, but introduce thick abstraction layers, hidden system prompt wrappers, complex debugging stack traces, and fast-moving breaking APIs.
2. **A Hand-Written Tool-Calling Loop (`backend/app/packs/markets/agent.py`):** A small (~60-line) explicit `for` loop calling the `google-genai` SDK directly, inspecting `response.function_calls`, executing matched Python functions, and appending `tool` responses back into `contents`.

## Decision
Implement a **hand-written tool-calling loop** directly in `backend/app/packs/markets/agent.py` rather than adopting an agent framework at this stage.

## Consequences
### Positive
- **Full Transparency & Debuggability:** Every prompt, tool schema, model call, tool execution (`[Agent] Calling tool: ...`), and conversation turn is explicitly visible in one short file with zero hidden magic.
- **Explicit Safety Bounds:** A hard `for _ in range(5):` loop caps tool-calling rounds to prevent runaway token spend or infinite loops, and unknown tool names fail gracefully.
- **Minimal Dependency Surface:** Depends only on the official `google-genai` SDK—no framework lock-in or heavy transitive dependency trees.

### Tradeoffs
- **Manual Plumbing:** Tool declarations (`TOOL_DEFINITIONS`) are explicitly converted into SDK `FunctionDeclaration` objects, and conversation history (`contents`) is managed by hand.
- **Future Migration Trigger:** If Phase 6+ requires multi-agent handoffs, long-running resumable graphs, or durable state checkpointing, we can introduce a workflow/orchestration framework cleanly behind `run_agent()`.
