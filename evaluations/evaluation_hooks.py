
import time

from copy import deepcopy

from strands.hooks import (
    HookProvider,
    HookRegistry,
    BeforeToolCallEvent,
    AfterToolCallEvent,
)


class EvaluationTraceHook(HookProvider):
    """Capture structured tool execution evidence."""

    def __init__(self):
        self.tool_calls = []
        self._pending_calls = {}

    def register_hooks(
        self,
        registry: HookRegistry,
    ) -> None:

        registry.add_callback(
            BeforeToolCallEvent,
            self.before_tool,
        )

        registry.add_callback(
            AfterToolCallEvent,
            self.after_tool,
        )

    def before_tool(
        self,
        event: BeforeToolCallEvent,
    ) -> None:

        tool_use = event.tool_use
        tool_id = tool_use["toolUseId"]

        trace = {
            "tool_use_id": tool_id,
            "tool_name": tool_use["name"],
            "arguments": deepcopy(
                tool_use.get("input", {})
            ),
            "status": "pending",
            "result": None,
            "duration_seconds": None,
        }

        self.tool_calls.append(trace)

        self._pending_calls[tool_id] = {
            "trace": trace,
            "started": time.perf_counter(),
        }

    def after_tool(
        self,
        event: AfterToolCallEvent,
    ) -> None:

        tool_id = event.tool_use["toolUseId"]

        pending = self._pending_calls.pop(
            tool_id,
            None,
        )

        if pending is None:
            return

        trace = pending["trace"]
        result = event.result

        trace["duration_seconds"] = round(
            time.perf_counter() - pending["started"],
            6,
        )

        if isinstance(result, Exception):
            trace["status"] = "error"
            trace["result"] = {
                "error": str(result)
            }

        elif isinstance(result, dict):
            trace["status"] = result.get(
                "status",
                "unknown",
            )
            trace["result"] = deepcopy(result)

        else:
            trace["status"] = "unknown"
            trace["result"] = str(result)

    def get_tool_calls(self):
        """Return an independent copy of captured traces."""

        return deepcopy(self.tool_calls)
