"""Metricas y estadisticas de proveedores (mixin de funciones).

Extraccion mecanica de las funciones de metricas/estadisticas del modulo
original ``harness/model_router/provider_health.py`` (sin cambios de
logica ni firmas).

Cada funcion recibe ``self`` como primer argumento (instancia de
MultiAPIProvider) para acceder a sus atributos internos.
"""

from __future__ import annotations

import logging
import time
from typing import Any

from harness.model_router.multi_provider_types import (
    ProviderHealth,
    ProviderStatus,
)

from .health import _update_percentiles

logger = logging.getLogger("harness.model_router.provider_health")


def get_stats(self) -> dict[str, Any]:
    """Retorna estadisticas completas de todos los proveedores.

    Returns:
        Diccionario con metricas por proveedor, incluyendo estado,
        latencias, costos, tasas de error y conteo de requests.
    """
    stats: dict[str, Any] = {
        "providers": {},
        "total_cost_usd": 0.0,
        "total_requests": 0,
        "global_health": ProviderStatus.UNKNOWN.value,
    }
    with self._lock:
        for pname in self._providers:
            config = self._providers[pname]["config"]
            pstats = _provider_stats(
                self, pname, config,
                self._health.get(pname), self._latency_history.get(pname),
            )
            stats["providers"][pname] = pstats
            stats["total_cost_usd"] += self._costs.get(pname, 0.0)
            stats["total_requests"] += self._request_counts.get(pname, 0)
    stats["total_cost_usd"] = round(stats["total_cost_usd"], 6)
    stats["global_health"] = _global_health(self)
    return stats


def _health_snapshot(health: ProviderHealth | None) -> dict[str, Any]:
    """Arma el bloque ``health`` de las estadísticas de un proveedor.

    Args:
        health: Estado de salud o None.

    Returns:
        Dict con métricas de salud o vacío si no hay estado.
    """
    if health is None:
        return {}
    return {
        "available": health.available,
        "status": health.status.value,
        "latency_p50_ms": round(health.latency_p50, 2),
        "latency_p95_ms": round(health.latency_p95, 2),
        "latency_p99_ms": round(health.latency_p99, 2),
        "error_rate": round(health.error_rate, 4),
        "consecutive_failures": health.consecutive_failures,
        "last_check": health.last_check,
    }


def _provider_stats(
    self: Any, pname: str, config: Any,
    health: ProviderHealth | None, history: Any,
) -> dict[str, Any]:
    """Construye el bloque de estadísticas de un proveedor.

    Args:
        self: Instancia de MultiAPIProvider.
        pname: Nombre del proveedor.
        config: Configuración del proveedor.
        health: Estado de salud o None.
        history: Historial de latencias o None.

    Returns:
        Dict con tier, modelos, salud, costos, requests y muestras.
    """
    return {
        "tier": config.tier,
        "models": config.models,
        "health": _health_snapshot(health),
        "costs": {"total_usd": round(self._costs.get(pname, 0.0), 6)},
        "requests": {
            "total": self._request_counts.get(pname, 0),
            "errors": self._error_counts.get(pname, 0),
        },
        "samples": len(history) if history else 0,
    }


def _global_health(self: Any) -> str:
    """Calcula el estado global agregado de los proveedores.

    Args:
        self: Instancia de MultiAPIProvider.

    Returns:
        Valor de ``ProviderStatus`` agregado.
    """
    all_available = all(
        self._health.get(p, ProviderHealth()).available
        for p in self._providers
    )
    any_available = any(
        self._health.get(p, ProviderHealth()).available
        for p in self._providers
    )
    if all_available and self._providers:
        return ProviderStatus.AVAILABLE.value
    if any_available:
        return ProviderStatus.DEGRADED.value
    return ProviderStatus.UNAVAILABLE.value

def get_provider_stats(self, name: str) -> dict[str, Any] | None:
    """Retorna estadisticas detalladas de un proveedor especifico.

    Args:
        name: Nombre del proveedor.

    Returns:
        Diccionario con metricas del proveedor o None si no existe.
    """
    all_stats = get_stats(self)
    return all_stats.get("providers", {}).get(name)

def _record_success(self, provider: str, latency_ms: float) -> None:
    """Registra una ejecucion exitosa y actualiza metricas de latencia.

    Args:
        provider: Nombre del proveedor.
        latency_ms: Latencia de la ejecucion en milisegundos.
    """
    with self._lock:
        self._latency_history[provider].append(latency_ms)
        self._request_counts[provider] += 1

        health = self._health.get(provider)
        if health is not None:
            health.last_success = time.time()
            health.consecutive_failures = 0
            health.status = ProviderStatus.AVAILABLE
            health.available = True
            _update_percentiles(self, provider, health)

def _record_error(self, provider: str, error: str) -> None:
    """Registra un error de ejecucion.

    Args:
        provider: Nombre del proveedor.
        error: Mensaje de error.
    """
    with self._lock:
        self._error_counts[provider] += 1
        self._request_counts[provider] += 1

        health = self._health.get(provider)
        if health is not None:
            health.consecutive_failures += 1
            if health.consecutive_failures >= 3:
                health.status = ProviderStatus.UNAVAILABLE
                health.available = False
            elif health.consecutive_failures >= 1:
                health.status = ProviderStatus.DEGRADED
