"""OpenTelemetry setup: one place to choose exporters, so the app code stays vendor-neutral.

OTEL_EXPORTER=otlp   → OTLP/HTTP to the Collector (docker compose), which fans out to Jaeger/Datadog/New Relic/...
OTEL_EXPORTER=console → print spans (default for local runs without the Collector)
Tests inject an InMemorySpanExporter instead.
"""
import os

from opentelemetry import metrics, trace
from opentelemetry.sdk.metrics import MeterProvider
from opentelemetry.sdk.resources import Resource
from opentelemetry.sdk.trace import TracerProvider
from opentelemetry.sdk.trace.export import BatchSpanProcessor, ConsoleSpanExporter, SimpleSpanProcessor

RESOURCE = Resource.create(
    {
        "service.name": "checkout",
        "service.version": "1.4.0",
        "deployment.environment.name": os.environ.get("DEPLOY_ENV", "lab"),
    }
)


def configure(span_exporter=None, metric_reader=None) -> None:
    provider = TracerProvider(resource=RESOURCE)
    if span_exporter is not None:
        provider.add_span_processor(SimpleSpanProcessor(span_exporter))
    elif os.environ.get("OTEL_EXPORTER") == "otlp":
        from opentelemetry.exporter.otlp.proto.http.trace_exporter import OTLPSpanExporter

        provider.add_span_processor(BatchSpanProcessor(OTLPSpanExporter()))  # honours OTEL_EXPORTER_OTLP_ENDPOINT
    elif os.environ.get("OTEL_EXPORTER") == "console":
        provider.add_span_processor(BatchSpanProcessor(ConsoleSpanExporter()))
    trace.set_tracer_provider(provider)

    readers = [metric_reader] if metric_reader is not None else []
    if metric_reader is None and os.environ.get("OTEL_EXPORTER") == "otlp":
        from opentelemetry.exporter.otlp.proto.http.metric_exporter import OTLPMetricExporter
        from opentelemetry.sdk.metrics.export import PeriodicExportingMetricReader

        readers = [PeriodicExportingMetricReader(OTLPMetricExporter(), export_interval_millis=10000)]
    metrics.set_meter_provider(MeterProvider(resource=RESOURCE, metric_readers=readers))
