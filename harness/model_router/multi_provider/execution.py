"""Ejecucion con failover (mixin ``_ExecutionMixin``).

Extraccion mecanica de los metodos de ejecucion/failover y delegados de
``MultiAPIProvider`` del modulo original (sin cambios de logica ni firmas).

Classes:
    _ExecutionMixin: Mixin con execute, execute_with_fallback,
        _execute_with_chain, _execute_on_provider y los delegados a
        provider_executors/provider_health usados por ``MultiAPIProvider``.
"""

from __future__ import annotations

import logging
import os
import time
from typing import Any, cast

from harness.model_router.multi_provider.multi_provider_helpers import (
    missing_api_key_result,
    resolve_max_tokens,
    unhandled_error_result,
)
from harness.model_router.multi_provider_types import (
    ExecutionResult,
    ProviderConfig,
)

logger = logging.getLogger("harness.model_router.multi_provider")


class _ExecutionMixin:
    """Mixin con la ejecucion multi-proveedor y el failover."""

    def execute(
        self, model: str, prompt: str, fallback: bool = True,
        agent_role: str = "*", max_tokens: int | None = None,
    ) -> ExecutionResult:
        """Ejecuta un prompt en el modelo solicitado con failover opcional.

        Busca el proveedor que ofrece el modelo especificado. Si falla y
        `fallback=True`, intenta con otros proveedores del mismo tier y luego
        de tiers inferiores.

        Args:
            model: Nombre del modelo a ejecutar.
            prompt: Texto de entrada para el modelo.
            fallback: Si es True, intenta failover a otros proveedores.
            agent_role: Rol del agente (para límite de tokens).
            max_tokens: Máximo de tokens de salida (opcional, sobreescribe
                el valor por rol).

        Returns:
            ExecutionResult con el resultado de la ejecución.

        WHY: Abstrae la complejidad de elegir proveedor, manejar fallos
        y reintentar automáticamente.
        WHERE: execute en MultiAPIProvider.
        """
        resolved_tokens = resolve_max_tokens(agent_role, max_tokens)
        primary = self._find_provider_for_model(model)
        if primary is None:
            return self._model_not_found_result(model)
        return self._execute_chain_with(model, prompt, primary, fallback, agent_role, resolved_tokens)

    def _model_not_found_result(self, model: str) -> ExecutionResult:
        """Construye el resultado de error cuando falta el modelo.

        Args:
            model: Nombre del modelo no encontrado.

        Returns:
            ExecutionResult fallido con reason WHAT/WHY/WHERE.
        """
        return ExecutionResult(
            success=False,
            output="",
            source="cloud",
            model=model,
            duration_ms=0,
            error=(
                f"Model '{model}' no encontrado en ningún proveedor registrado. "
                "WHY: El modelo debe estar listado en algún ProviderConfig.models. "
                "WHERE: execute"
            ),
        )

    def _execute_chain_with(
        self, model: str, prompt: str, primary: str, fallback: bool,
        agent_role: str, max_tokens: int,
    ) -> ExecutionResult:
        """Ejecuta la cadena de failover con el proveedor primario dado.

        Args:
            model: Nombre del modelo a ejecutar.
            prompt: Texto de entrada para el modelo.
            primary: Proveedor primario que ofrece el modelo.
            fallback: Si es True, intenta failover a otros proveedores.
            agent_role: Rol del agente (para límite de tokens).
            max_tokens: Máximo de tokens de salida ya resuelto.

        Returns:
            ExecutionResult del primer éxito o último error.
        """
        return self._execute_with_chain(
            model=model,
            prompt=prompt,
            primary_provider=primary,
            fallback=fallback,
            agent_role=agent_role,
            max_tokens=max_tokens,
        )

    def execute_with_fallback(
        self,
        model: str,
        prompt: str,
        agent_role: str = "*",
        max_tokens: int | None = None,
    ) -> ExecutionResult:
        """Ejecuta un modelo intentando múltiples proveedores en orden.

        A diferencia de execute(), este método ITERA sobre todos los
        proveedores registrados que tengan el modelo, en orden de tier
        (premium > standard > budget), hasta que uno responda exitosamente.

        Args:
            model: Nombre del modelo a ejecutar.
            prompt: Texto de entrada.
            agent_role: Rol del agente para límite de tokens.
            max_tokens: Máximo de tokens de salida.

        Returns:
            ExecutionResult con el primer resultado exitoso, o el último
            error si todos fallan.
        """
        return self.execute(
            model=model,
            prompt=prompt,
            fallback=True,
            agent_role=agent_role,
            max_tokens=max_tokens,
        )

    def _execute_with_chain(
        self, model: str, prompt: str, primary_provider: str,
        fallback: bool, agent_role: str, max_tokens: int,
    ) -> ExecutionResult:
        """Ejecuta en cadena: primario + failover ordenado por tier.

        Args:
            model: Modelo a ejecutar.
            prompt: Prompt de entrada.
            primary_provider: Proveedor primario.
            fallback: Habilitar failover.
            agent_role: Rol del agente.
            max_tokens: Límite de tokens de salida.

        Returns:
            ExecutionResult del primer éxito o último error.
        """
        candidates = self._build_candidates(model, primary_provider, fallback)
        last_error: str | None = None
        start = time.perf_counter()
        for provider_name in candidates:
            outcome = self._try_provider_chain(provider_name, model, prompt, max_tokens, start)
            if outcome is None:
                continue
            result, last_error = outcome
            if result is not None:
                return result
        return self._chain_exhausted_result(model, start, last_error)

    def _build_candidates(
        self, model: str, primary_provider: str, fallback: bool
    ) -> list[str]:
        """Construye la secuencia de proveedores a intentar.

        Args:
            model: Modelo a ejecutar.
            primary_provider: Proveedor primario.
            fallback: Habilitar failover a otros proveedores.

        Returns:
            Lista ordenada de nombres de proveedores.
        """
        candidates = [primary_provider]
        if fallback:
            rest = self._get_other_providers_for_model(model, primary_provider)
            candidates.extend(rest)
        return candidates

    def _active_provider_config(self, provider_name: str) -> ProviderConfig | None:
        """Devuelve la config del proveedor si está registrado y disponible.

        Args:
            provider_name: Nombre del proveedor candidato.

        Returns:
            ProviderConfig activo o None si debe omitirse.
        """
        with self._lock:
            config: ProviderConfig | None = self._providers.get(provider_name, {}).get("config")
        if config is None:
            return None
        health = self._health.get(provider_name)
        if health is not None and not health.available:
            logger.debug(
                "Skipping provider '%s' (unavailable). WHERE: _execute_with_chain",
                provider_name,
            )
            return None
        return config

    def _try_provider_chain(
        self, provider_name: str, model: str, prompt: str,
        max_tokens: int, start: float,
    ) -> tuple[ExecutionResult | None, str | None] | None:
        """Intenta un proveedor de la cadena y clasifica el resultado.

        Args:
            provider_name: Proveedor candidato.
            model: Modelo a ejecutar.
            prompt: Prompt de entrada.
            max_tokens: Límite de tokens de salida.
            start: Marca de tiempo inicial.
        Returns:
            None si se omite; (resultado, None) si ok; (None, error) si falla.
        """
        config = self._active_provider_config(provider_name)
        if config is None:
            return None
        logger.debug(
            "Attempting provider '%s' for model '%s'. WHERE: _execute_with_chain",
            provider_name, model,
        )
        result = self._execute_on_provider(
            provider_name=provider_name, config=config, model=model,
            prompt=prompt, max_tokens=max_tokens,
        )
        if result.success:
            return self._chain_success(provider_name, result, start), None
        self._chain_failure(provider_name, model, result.error)
        return None, result.error

    def _chain_success(
        self, provider_name: str, result: ExecutionResult, start: float
    ) -> ExecutionResult:
        """Registra el éxito del proveedor y anota latencia/proveedor.

        Args:
            provider_name: Proveedor que respondió.
            result: Resultado exitoso a completar.
            start: Marca de tiempo inicial del failover.

        Returns:
            El mismo resultado con duración y proveedor anotados.
        """
        elapsed = (time.perf_counter() - start) * 1000
        result.duration_ms = round(elapsed, 2)
        result.provider = provider_name
        self._record_success(provider_name, elapsed)
        return result

    def _chain_failure(
        self, provider_name: str, model: str, error: str | None
    ) -> None:
        """Registra el fallo de un proveedor y loguea el failover.

        Args:
            provider_name: Proveedor que falló.
            model: Modelo solicitado.
            error: Mensaje de error devuelto por el proveedor.
        """
        self._record_error(provider_name, error or "Unknown error")
        logger.warning(
            "Provider '%s' falló para modelo '%s': %s. "
            "WHY: Failover al siguiente proveedor. "
            "WHERE: _execute_with_chain",
            provider_name, model, error,
        )

    def _chain_exhausted_result(
        self, model: str, start: float, last_error: str | None
    ) -> ExecutionResult:
        """Construye el resultado final cuando todos los proveedores fallan.

        Args:
            model: Modelo solicitado.
            start: Marca de tiempo inicial del failover.
            last_error: Último error observado.

        Returns:
            ExecutionResult fallido con el último error y duración total.
        """
        elapsed = (time.perf_counter() - start) * 1000
        return ExecutionResult(
            success=False,
            output="",
            source="cloud",
            model=model,
            duration_ms=round(elapsed, 2),
            error=(
                f"Todos los proveedores fallaron para modelo '{model}'. "
                f"Último error: {last_error}. "
                "WHY: La cadena de failover se agotó. "
                "WHERE: _execute_with_chain"
            ),
        )

    def _execute_on_provider(
        self, provider_name: str, config: ProviderConfig,
        model: str, prompt: str, max_tokens: int,
    ) -> ExecutionResult:
        """Ejecuta el prompt en un proveedor específico usando su API.

        Args:
            provider_name: Nombre del proveedor.
            config: Configuración del proveedor.
            model: Modelo a usar.
            prompt: Prompt de entrada.
            max_tokens: Máximo de tokens de salida.

        Returns:
            ExecutionResult del proveedor.
        """
        api_key = os.environ.get(config.api_key_env, "")
        if not api_key:
            return missing_api_key_result(config, provider_name, model)
        result = self._dispatch_provider(
            provider_name, config, api_key, model, prompt, max_tokens
        )
        self._track_provider_cost(provider_name, model, result)
        result.provider = provider_name
        return result

    def _dispatch_provider(
        self, provider_name: str, config: ProviderConfig, api_key: str,
        model: str, prompt: str, max_tokens: int,
    ) -> ExecutionResult:
        """Despacha al handler del proveedor y captura errores no manejados.

        Args:
            provider_name: Nombre del proveedor.
            config: Configuración del proveedor.
            api_key: Clave API resuelta.
            model: Modelo a usar.
            prompt: Prompt de entrada.
            max_tokens: Máximo de tokens de salida.

        Returns:
            ExecutionResult del provider o resultado de error.
        """
        try:
            return self._invoke_handler(
                provider_name, config, api_key, model, prompt, max_tokens
            )
        except Exception as exc:  # noqa: BLE001
            logger.error(
                "Error no manejado en provider '%s' modelo '%s': %s. "
                "WHERE: _execute_on_provider",
                provider_name, model, exc,
            )
            return unhandled_error_result(provider_name, model, exc)

    def _invoke_handler(
        self, provider_name: str, config: ProviderConfig, api_key: str,
        model: str, prompt: str, max_tokens: int,
    ) -> ExecutionResult:
        """Selecciona y ejecuta el handler según el tipo de proveedor.

        Args:
            provider_name: Nombre del proveedor.
            config: Configuración del proveedor.
            api_key: Clave API resuelta.
            model: Modelo a usar.
            prompt: Prompt de entrada.
            max_tokens: Máximo de tokens de salida.

        Returns:
            ExecutionResult producido por el handler elegido.
        """
        pname = provider_name.lower()
        if pname == "anthropic":
            return cast(ExecutionResult, self._execute_anthropic(config, api_key, model, prompt, max_tokens))
        if pname == "google":
            return cast(ExecutionResult, self._execute_google(config, api_key, model, prompt, max_tokens))
        if pname in ("openai", "mistral", "deepseek", "zenfree"):
            return cast(ExecutionResult, self._execute_openai_compat(config, api_key, model, prompt, max_tokens))
        logger.debug(
            "Provider '%s' no tiene handler específico, usando OpenAI-compat. "
            "WHERE: _execute_on_provider",
            provider_name,
        )
        return cast(ExecutionResult, self._execute_openai_compat(config, api_key, model, prompt, max_tokens))

    def _track_provider_cost(
        self, provider_name: str, model: str, result: ExecutionResult
    ) -> None:
        """Registra el costo si la ejecución fue exitosa con tokens.

        Args:
            provider_name: Nombre del proveedor.
            model: Modelo usado.
            result: Resultado de la ejecución.
        """
        if result.success and result.tokens_used > 0:
            cost = self._track_cost(provider_name, model, result.tokens_used)
            logger.debug(
                "Provider '%s' cost: $%.6f for %d tokens. WHERE: _execute_on_provider",
                provider_name, cost, result.tokens_used,
            )

    def _execute_openai_compat(self, config, api_key, prompt, max_tokens, temperature):
        from harness.model_router.provider_executors import execute_openai_compat
        return execute_openai_compat(self, config, api_key, prompt, max_tokens, temperature)

    def _execute_anthropic(self, config, api_key, prompt, max_tokens, temperature):
        from harness.model_router.provider_executors import execute_anthropic
        return execute_anthropic(self, config, api_key, prompt, max_tokens, temperature)

    def _execute_google(self, config, api_key, prompt, max_tokens, temperature):
        from harness.model_router.provider_executors import execute_google
        return execute_google(self, config, api_key, prompt, max_tokens, temperature)

    def _start_health_checks(self) -> None:
        """Inicia health checks en background (delegado)."""
        from harness.model_router.provider_health import _start_health_checks as _hc
        _hc(self)

    def stop_health_checks(self) -> None:
        """Detiene health checks (delegado)."""
        from harness.model_router.provider_executors import stop_health_checks as _shc
        _shc(self)

    def _track_cost(self, provider, model, tokens):
        """Trackea costos (delegado)."""
        from harness.model_router.provider_executors import _track_cost as _tc
        return _tc(self, provider, model, tokens)

    def _calculate_cost(self, provider, tokens):
        """Calcula costo (delegado)."""
        from harness.model_router.provider_executors import _calculate_cost as _cc
        return _cc(self, provider, tokens)

    def _find_provider_for_model(self, model: str) -> str | None:
        """Busca proveedor optimo para un modelo (delegado)."""
        from harness.model_router.provider_executors import (
            _find_provider_for_model as _fp,
        )
        return _fp(self, model)

    def get_stats(self) -> dict[str, Any]:
        """Retorna estadisticas completas (delegado)."""
        from harness.model_router.provider_health import get_stats as _gs
        return _gs(self)
