"""Verify packaged OpenTelemetry span generation."""

import platform

from opentelemetry import trace
from opentelemetry.sdk.trace import TracerProvider
from opentelemetry.sdk.trace.export import SimpleSpanProcessor
from opentelemetry.sdk.trace.export.in_memory_span_exporter import (
    InMemorySpanExporter,
)
from opentelemetry.trace import Status, StatusCode

print("Operating system:", platform.system())
print("Architecture:", platform.machine())

provider = trace.get_tracer_provider()

print("Tracer provider:", type(provider))

assert isinstance(provider, TracerProvider), (
    "OpenTelemetry SDK provider was not initialized"
)

print("[PASS] OTEL-001: SDK tracer provider initialized")

exporter = InMemorySpanExporter()

provider.add_span_processor(
    SimpleSpanProcessor(exporter)
)

tracer = trace.get_tracer(
    "carbuyingagent.runtime.validation"
)

with tracer.start_as_current_span(
    "agentcore-runtime-validation"
) as span:

    context = span.get_span_context()

    assert context.is_valid
    assert span.is_recording()

    span.set_attribute("validation.platform", "linux-arm64")
    span.set_attribute("validation.offline", True)
    span.set_status(Status(StatusCode.OK))

    print("[PASS] OTEL-002: Valid recording span created")

assert provider.force_flush(timeout_millis=5000)

spans = exporter.get_finished_spans()

assert len(spans) == 1, (
    f"Expected one completed span, got {len(spans)}"
)

print("[PASS] OTEL-003: Completed span captured locally")

finished = spans[0]

assert finished.name == "agentcore-runtime-validation"
assert finished.context.trace_id != 0
assert finished.context.span_id != 0
assert finished.end_time >= finished.start_time

print("[PASS] OTEL-004: Span identity and timing verified")

assert finished.attributes["validation.platform"] == "linux-arm64"
assert finished.attributes["validation.offline"] is True
assert finished.status.status_code == StatusCode.OK

print("[PASS] OTEL-005: Span attributes and status verified")

print("Span name:", finished.name)
print("Trace ID:", f"{finished.context.trace_id:032x}")
print("Span ID:", f"{finished.context.span_id:016x}")
print("Span status:", finished.status.status_code.name)

print("Span duration milliseconds:", (
    finished.end_time - finished.start_time
) / 1_000_000)

print("External telemetry delivery: NOT TESTED")
print("AWS inference: NOT PERFORMED")
print("OPENTELEMETRY SPAN TEST: PASS")
