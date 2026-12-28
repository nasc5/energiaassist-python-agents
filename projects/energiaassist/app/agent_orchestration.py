"""Deterministic, offline multi-agent orchestration primitives.

Agents are injected callables with narrow responsibilities. This module does
not create LLM clients, execute tools, access databases or perform side effects.
"""
from collections.abc import Callable, Iterable

from typing import Any


Agent = Callable[[dict[str, Any]], dict[str, Any]]


class AgentContractError(ValueError):
    """Raised when an agent violates its declared input/output contract."""


def run_agent_pipeline(
    request: dict[str, Any],
    agents: Iterable[dict[str, Any]],
    *,
    max_steps: int = 5,
) -> dict[str, Any]:
    """Run named agents sequentially with validated, auditable hand-offs.

    Each agent spec requires a unique non-empty name, callable 'run', and
    optional 'required_output_keys'. An agent receives a fresh context copy
    containing the original request and prior validated outputs. It must
    return a dictionary. A result with status='abstain' stops the pipeline.
    """
    if not isinstance(request, dict):
        raise TypeError("request must be a dictionary")
    if isinstance(max_steps, bool) or not isinstance(max_steps, int) or max_steps < 1:
        raise ValueError("max_steps must be a positive integer")

    specs = list(agents)
    if not specs:
        raise ValueError("At least one agent is required")
    if len(specs) > max_steps:
        raise ValueError("Pipeline exceeds max_steps")

    names: set[str] = set()
    trace: list[dict[str, Any]] = []
    context: dict[str, Any] = {"request": dict(request), "agent_outputs": {}}

    for index, spec in enumerate(specs):
        if not isinstance(spec, dict):
            raise TypeError("Each agent specification must be a dictionary")
        name = spec.get("name")
        runner = spec.get("run")
        required = spec.get("required_output_keys", [])
        if not isinstance(name, str) or not name.strip():
            raise ValueError("Each agent requires a non-empty name")
        if name in names:
            raise ValueError(f"Duplicate agent name: {name}")
        if not callable(runner):
            raise TypeError(f"Agent {name!r} requires a callable run")
        if not isinstance(required, (list, tuple)) or any(not isinstance(key, str) for key in required):
            raise TypeError("required_output_keys must be a list or tuple of strings")
        names.add(name)

        try:
            output = runner({
                "request": dict(context["request"]),
                "agent_outputs": dict(context["agent_outputs"]),
            })
        except Exception as exc:  # noqa: BLE001
            trace.append({
                "agent": name,
                "status": "error",
                "error_type": type(exc).__name__,
                "step": index + 1,
            })
            return {
                "status": "error",
                "final_output": None,
                "trace": trace,
                "completed_agents": len(trace) - 1,
                "stopped_at": name,
            }

        if not isinstance(output, dict):
            raise AgentContractError(f"Agent {name!r} must return a dictionary")
        missing = [key for key in required if key not in output]
        if missing:
            raise AgentContractError(
                f"Agent {name!r} omitted required output keys: {missing}"
            )

        safe_output = dict(output)
        context["agent_outputs"][name] = safe_output
        status = safe_output.get("status", "completed")
        trace.append({
            "agent": name,
            "status": status,
            "output_keys": sorted(safe_output),
            "step": index + 1,
        })
        if status == "abstain":
            return {
                "status": "abstained",
                "final_output": safe_output,
                "trace": trace,
                "completed_agents": len(trace),
                "stopped_at": name,
            }

    return {
        "status": "completed",
        "final_output": dict(context["agent_outputs"][names and specs[-1]["name"]]),
        "trace": trace,
        "completed_agents": len(trace),
        "stopped_at": None,
    }
