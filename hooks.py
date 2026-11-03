import logging
import time

from strands.hooks import (
    HookProvider,
    HookRegistry,
    BeforeToolCallEvent,
    AfterToolCallEvent,
)


logger = logging.getLogger("car-buying-agent")


class ToolLoggingHook(HookProvider):
    """Log tool execution and measure execution time."""

    def __init__(self):
        self.start_times = {}

    def register_hooks(self, registry: HookRegistry) -> None:
        registry.add_callback(
            BeforeToolCallEvent,
            self.before_tool
        )

        registry.add_callback(
            AfterToolCallEvent,
            self.after_tool
        )

    def before_tool(self, event: BeforeToolCallEvent) -> None:
        tool_name = event.tool_use["name"]
        tool_id = event.tool_use["toolUseId"]

        self.start_times[tool_id] = time.perf_counter()

        logger.info("Tool started: %s", tool_name)

    def after_tool(self, event: AfterToolCallEvent) -> None:
        tool_name = event.tool_use["name"]
        tool_id = event.tool_use["toolUseId"]

        started = self.start_times.pop(tool_id, None)

        duration = (
            time.perf_counter() - started
            if started is not None
            else 0.0
        )

        result = event.result

        failed = (
            isinstance(result, Exception)
            or (
                isinstance(result, dict)
                and result.get("status") == "error"
            )
        )

        if failed:
            logger.warning(
                "Tool returned an error or was blocked: %s | Duration: %.3fs",
                tool_name,
                duration,
            )
            
        else:
            logger.info(
                "Tool completed: %s | Duration: %.3fs",
                tool_name,
                duration,
            )

    