"""Tests para local_executor — cerrar el loop: triviales se EJECUTAN en local (ADR-0077).

Auditoria 2026-09-08: la DECISION trivial->local es correcta (10/10 en
simulacion, run.py:420 vivo, Ollama disponible) pero OllamaClient.generate
no tenia callers productivos: el modelo externo hacia el trabajo y el
routing era solo telemetria. Este modulo ejecuta tareas cerradas
(resumir/formatear/extraer/traducir/contar) en el tier local con allowlist
estricta + fallback a cloud ante cualquier fallo.
"""


import threading
import time

from harness.model_router.local_executor import (
    LocalExecutor,
)


class _FakeTiers:
    """OllamaTierRouter fake: tier fijo por constructor."""

    def __init__(self, tier) -> None:
        self._tier = tier

    def tier_for_task(self, task: str):
        return self._tier

    def model_for(self, tier) -> str:
        return f"fake-{tier.value}"


class _FakeClient:
    """OllamaClient fake con generate programable."""

    def __init__(self, available: bool = True, output: str = "respuesta local") -> None:
        self._available = available
        self._output = output
        self.calls: list[str] = []

    def is_available(self) -> bool:
        return self._available

    def generate(self, model: str, prompt: str, **kwargs) -> dict:
        self.calls.append(prompt)
        self.last_kwargs = kwargs
        return {"response": self._output, "model": model}


class _FakeUnsloth:
    """UnslothClient fake (generate retorna str directo)."""

    def __init__(self, available: bool = True, models: list | None = None) -> None:
        self._available = available
        self._models = models if models is not None else ["unsloth/m1"]
        self.calls: list[str] = []

    def is_available(self) -> bool:
        return self._available

    def list_models(self) -> list[str]:
        return list(self._models)

    def generate(self, model: str, prompt: str, **kwargs) -> str:
        self.calls.append(prompt)
        return "respuesta unsloth"


def _executor(**kw):
    from harness.model_router.ollama_tiers import CapabilityTier

    tiers = _FakeTiers(kw.pop("tier", CapabilityTier.FAST))
    # VRAM hermetica por DI: sin GPU real en tests (inmune a purgas de
    # sys.modules como las de test_lazy_loading). El escenario sin-VRAM
    # se cubre con vram_check explicito en sus propios tests.
    kw.setdefault("vram_check", lambda model: True)
    # Sin dato de GPU (None) no hay degradacion por gpu_guard en los tests
    # genericos; la degradacion se prueba con free_vram explicito.
    kw.setdefault("free_vram", lambda: None)
    return LocalExecutor(client=kw.pop("client", _FakeClient()), tiers=tiers, **kw)


class _FakeBackendManager:
    """LlamaSwapManager fake: enciende el cliente al arrancar el backend.

    Args:
        starts: True si ensure_running logra levantar el backend.
        model_ok: resultado de ensure_model.
        client: cliente a "encender" cuando el backend arranca.
    """

    def __init__(self, starts: bool = True, model_ok: bool = True, client=None) -> None:
        self._starts = starts
        self._model_ok = model_ok
        self._client = client
        self.ensured: list[str] = []

    def ensure_running(self) -> bool:
        if self._starts and self._client is not None:
            self._client._available = True
        return self._starts

    def ensure_model(self, model: str) -> bool:
        self.ensured.append(model)
        return self._model_ok


class _EchoClient(_FakeClient):
    """Cliente fake que devuelve el prompt (permite verificar el orden)."""

    def generate(self, model: str, prompt: str, **kwargs) -> dict:
        self.calls.append(prompt)
        return {"response": f"eco::{prompt}", "model": model}


class _ConcurrencyClient(_FakeClient):
    """Cliente fake que mide el pico de hilos concurrentes en generate.

    Args:
        delay: Segundos que "duerme" cada generate.
    """

    def __init__(self, delay: float = 0.1) -> None:
        super().__init__()
        self.delay = delay
        self._lock = threading.Lock()
        self._active = 0
        self.max_active = 0

    def generate(self, model: str, prompt: str, **kwargs) -> dict:
        with self._lock:
            self._active += 1
            self.max_active = max(self.max_active, self._active)
        time.sleep(self.delay)
        with self._lock:
            self._active -= 1
        self.calls.append(prompt)
        return {"response": "respuesta local concurrente", "model": model}


def test_execute_batch_preserves_input_order() -> None:
    """execute_batch mantiene el orden de entrada (pool.map ordenado)."""
    ex = _executor(client=_EchoClient(), max_parallel=4)
    tasks = ["resume a", "resume b", "resume c", "resume d"]
    results = ex.execute_batch(tasks)
    assert len(results) == 4
    for task, result in zip(tasks, results, strict=True):
        assert result.executed_locally is True
        assert task in result.output
    assert ex.local_tasks == 4
    assert ex.cloud_tasks == 0


def test_execute_batch_runs_concurrently() -> None:
    """execute_batch solapa tareas: pico de hilos > 1 y menos que el secuencial."""
    client = _ConcurrencyClient(delay=0.1)
    ex = _executor(client=client, max_parallel=4)
    tasks = [f"resume tarea {i}" for i in range(4)]
    start = time.monotonic()
    results = ex.execute_batch(tasks)
    elapsed = time.monotonic() - start
    assert all(result.executed_locally for result in results)
    assert client.max_active >= 2
    # Con 4 tareas de 0.1s, secuencial >= 0.4s; concurrente queda muy por debajo.
    assert elapsed < len(tasks) * client.delay


def test_execute_batch_empty_returns_empty() -> None:
    """execute_batch de una lista vacia no lanza ni crea pool."""
    ex = _executor()
    assert ex.execute_batch([]) == []


def test_execute_batch_counters_are_thread_safe() -> None:
    """Los contadores reflejan exactamente las tareas pese al paralelismo."""
    ex = _executor(client=_EchoClient(), max_parallel=4)
    ex.execute_batch([f"resume {i}" for i in range(8)])
    assert ex.local_tasks == 8
    assert ex.cloud_tasks == 0
