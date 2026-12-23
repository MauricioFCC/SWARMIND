#!/usr/bin/env python3
"""
Structured logging utility for Swarmind with JSON format, correlation IDs,
and RED metrics (Rate, Errors, Duration).

Integrado desde observability_logging.py (raíz) → harness/observability/logging.py
para eliminar código muerto y unificar la configuración de logging.
"""

from __future__ import annotations

import json
import logging
import time
import uuid
from collections.abc import Callable
from contextvars import ContextVar
from functools import wraps
from typing import Any

_Decorator = Callable[[Callable[..., Any]], Callable[..., Any]]

# Context variables for tracing
correlation_id_var: ContextVar[str | None] = ContextVar("correlation_id", default=None)
trace_id_var: ContextVar[str | None] = ContextVar("trace_id", default=None)
span_id_var: ContextVar[str | None] = ContextVar("span_id", default=None)

# Metrics storage (in production, this would go to a metrics backend like Prometheus)
_metrics: dict[str, Any] = {
    "request_count": 0,
    "error_count": 0,
    "total_duration": 0.0,
}


def _base_log_fields(
    formatter: logging.Formatter, record: logging.LogRecord
) -> dict[str, Any]:
    """Construye los campos base de una entrada de log estructurada.

    Args:
        formatter: Formatter usado para dar formato al timestamp.
        record: Registro de logging original.

    Returns:
        Dict con timestamp, nivel, logger, mensaje, modulo, funcion y linea.
    """
    return {
        "timestamp": formatter.formatTime(record, formatter.datefmt),
        "level": record.levelname,
        "logger": record.name,
        "message": record.getMessage(),
        "module": record.module,
        "function": record.funcName,
        "line": record.lineno,
    }


def _add_trace_fields(log_entry: dict[str, Any]) -> None:
    """Agrega los IDs de traza activos a la entrada de log.

    Args:
        log_entry: Entrada de log mutable a completar.
    """
    corr_id = correlation_id_var.get()
    if corr_id:
        log_entry["correlation_id"] = corr_id
    trace_id = trace_id_var.get()
    if trace_id:
        log_entry["trace_id"] = trace_id
    span_id = span_id_var.get()
    if span_id:
        log_entry["span_id"] = span_id


def _add_exception_and_extra(
    log_entry: dict[str, Any], formatter: logging.Formatter, record: logging.LogRecord
) -> None:
    """Agrega excepcion y campos ``extra_fields`` a la entrada de log.

    Args:
        log_entry: Entrada de log mutable a completar.
        formatter: Formatter usado para dar formato a la excepcion.
        record: Registro de logging original.
    """
    if record.exc_info:
        log_entry["exception"] = formatter.formatException(record.exc_info)
    if hasattr(record, "extra_fields"):
        log_entry.update(record.extra_fields)  # type: ignore[arg-type]


class _JSONFormatter(logging.Formatter):
    """Formateador que serializa cada registro como JSON estructurado."""

    def format(self, record: logging.LogRecord) -> str:
        """Serializa un ``LogRecord`` a una linea JSON.

        Args:
            record: Registro de logging a formatear.

        Returns:
            Cadena JSON con los campos del registro.
        """
        log_entry = _base_log_fields(self, record)
        _add_trace_fields(log_entry)
        _add_exception_and_extra(log_entry, self, record)
        return json.dumps(log_entry, ensure_ascii=False)


def setup_structured_logging(level: int = logging.INFO) -> None:
    """
    Configure structured JSON logging for the application.

    Args:
        level: Logging level (default: INFO)
    """
    # Configure root logger
    root_logger = logging.getLogger()
    root_logger.setLevel(level)

    # Remove existing handlers
    for handler in root_logger.handlers[:]:
        root_logger.removeHandler(handler)

    # Add console handler with JSON formatter
    handler = logging.StreamHandler()
    handler.setFormatter(_JSONFormatter())
    root_logger.addHandler(handler)


def set_trace_context(
    correlation_id: str | None = None,
    trace_id: str | None = None,
    span_id: str | None = None,
) -> None:
    """
    Set trace context variables for the current execution context.

    Args:
        correlation_id: Correlation ID for grouping related operations
        trace_id: Trace ID for distributed tracing
        span_id: Span ID for the current operation
    """
    if correlation_id is not None:
        correlation_id_var.set(correlation_id)
    if trace_id is not None:
        trace_id_var.set(trace_id)
    if span_id is not None:
        span_id_var.set(span_id)


def generate_correlation_id() -> str:
    """Generate a new correlation ID."""
    return str(uuid.uuid4())


def generate_trace_id() -> str:
    """Generate a new trace ID."""
    return str(uuid.uuid4())


def generate_span_id() -> str:
    """Generate a new span ID."""
    return str(uuid.uuid4())


def _init_operation_trace() -> None:
    """Inicializa los IDs de traza y los publica en el contexto actual."""
    corr_id = correlation_id_var.get() or generate_correlation_id()
    trace_id = trace_id_var.get() or generate_trace_id()
    span_id = generate_span_id()
    set_trace_context(correlation_id=corr_id, trace_id=trace_id, span_id=span_id)


def _log_operation_start(
    func: Callable[..., Any], op_name: str, args: tuple[Any, ...], kwargs: dict[str, Any]
) -> None:
    """Registra la entrada de una operacion observada.

    Args:
        func: Funcion decorada.
        op_name: Nombre de la operacion.
        args: Argumentos posicionales recibidos.
        kwargs: Argumentos nombrados recibidos.
    """
    logging.getLogger(func.__module__).info(
        f"Starting operation: {op_name}",
        extra={  # type: ignore[arg-type]
            "extra_fields": {
                "operation": op_name,
                "operation_type": "start",
                "args_count": len(args),
                "kwargs_count": len(kwargs),
            }
        },
    )


def _log_operation_error(func: Callable[..., Any], op_name: str, error: Exception) -> None:
    """Registra la excepcion de una operacion observada.

    Args:
        func: Funcion decorada.
        op_name: Nombre de la operacion.
        error: Excepcion capturada.
    """
    logging.getLogger(func.__module__).exception(
        f"Operation failed: {op_name}",
        extra={  # type: ignore[arg-type]
            "extra_fields": {
                "operation": op_name,
                "operation_type": "error",
                "error_type": type(error).__name__,
                "error_message": str(error),
            }
        },
    )


def _finalize_operation(
    func: Callable[..., Any], op_name: str, start_time: float, success: bool
) -> None:
    """Actualiza metricas, registra el cierre y limpia el span activo.

    Args:
        func: Funcion decorada.
        op_name: Nombre de la operacion.
        start_time: Instante de inicio de la operacion.
        success: True si la operacion termino sin excepcion.
    """
    duration = time.time() - start_time
    _metrics["request_count"] += 1
    if not success:
        _metrics["error_count"] += 1
    _metrics["total_duration"] += duration
    logging.getLogger(func.__module__).info(
        f"Completed operation: {op_name}",
        extra={  # type: ignore[arg-type]
            "extra_fields": {
                "operation": op_name,
                "operation_type": "end",
                "duration_seconds": duration,
                "success": success,
            }
        },
    )
    span_id_var.set(None)


def _build_observability_decorator(operation_name: str | None) -> _Decorator:
    """Construye el decorador de observabilidad para una operacion.

    Args:
        operation_name: Nombre de la operacion o None.

    Returns:
        Decorador que envuelve funciones con logging, metricas y traza.
    """
    def decorator(func: Callable[..., Any]) -> Callable[..., Any]:
        """Envuelve ``func`` con el wrapper de observabilidad."""
        @wraps(func)
        def wrapper(*args: Any, **kwargs: Any) -> Any:
            """Ejecuta ``func`` registrando traza, metricas y errores."""
            _init_operation_trace()
            op_name = operation_name or f"{func.__module__}.{func.__name__}"
            start_time = time.time()
            success = False
            try:
                _log_operation_start(func, op_name, args, kwargs)
                result = func(*args, **kwargs)
                success = True
                return result
            except Exception as e:
                _log_operation_error(func, op_name, e)
                raise
            finally:
                _finalize_operation(func, op_name, start_time, success)
        return wrapper
    return decorator


def with_observability(operation_name: str | None = None):
    """
    Decorator that adds observability (logging, metrics, tracing) to a function.

    Args:
        operation_name: Name of the operation (defaults to function name)

    Returns:
        Decorated function with observability
    """
    return _build_observability_decorator(operation_name)


def log_metrics() -> dict[str, Any]:
    """
    Get current metrics values.

    Returns:
        Dictionary with current metrics
    """
    total_requests = _metrics["request_count"]
    error_rate = (_metrics["error_count"] / total_requests * 100) if total_requests > 0 else 0
    avg_duration = (_metrics["total_duration"] / total_requests) if total_requests > 0 else 0

    return {
        "request_count": _metrics["request_count"],
        "error_count": _metrics["error_count"],
        "error_rate_percent": round(error_rate, 2),
        "total_duration_seconds": round(_metrics["total_duration"], 2),
        "average_duration_seconds": round(avg_duration, 3),
        "requests_per_second": round(_metrics["request_count"] / max(_metrics["total_duration"], 1), 2),
    }


def reset_metrics() -> None:
    """Reset all metrics to zero."""
    global _metrics
    _metrics = {
        "request_count": 0,
        "error_count": 0,
        "total_duration": 0.0,
    }

