"""Tests de opencode local config (parte 2): invariantes finales y mutaciones."""
from __future__ import annotations

import json
from pathlib import Path

import pytest

from harness.tests.test_opencode_local_config import (
    CONFIG_PATH,
    EXPECTED_CLOUD_PROVIDER,
    EXPECTED_DEFAULT_MODEL,
    EXPECTED_PROVIDER,
    STALE_BASE_URL_MARKER,
    STALE_PROVIDERS,
    _agent_entries,
    _declared_models,
    _model_name,
    _model_prefix,
    _provider_ids,
    _read_config,
    _small_model_ref,
    _valid_config,
    _valid_config_v1,
    check_base_url,
    check_default_model_is_declared,
    check_local_config,
    check_model_prefix,
    check_no_stale_base_url,
    check_no_stale_ollama_provider,
)


def test_agent_models_are_declared_local() -> None:
    """Cada agente usa el oraculo cloud O un modelo local DECLARADO.

    Politica LOCAL SOLO TRIVIAL (2026-10-10): TODOS los agentes (workers) van
    al oraculo cloud (`opencode-go/deepseek-v4.1-flash`) porque los LLM
    locales carecen de calidad frontier; el local (mimo) se reserva para
    small_model (tareas triviales). Si un agente apunta a `llamacpp`, su
    modelo DEBE estar declarado en la flota.
    """
    config = _read_config()
    agents = _agent_entries(config)
    assert agents, "debe declararse al menos un agente"
    declared = _declared_models(config)
    for name, spec in agents.items():
        model = spec.get("model")
        prefix = _model_prefix(model)
        if prefix == EXPECTED_CLOUD_PROVIDER:
            # Politica LOCAL SOLO TRIVIAL: todos los agentes pueden ir al oraculo.
            continue
        assert prefix == EXPECTED_PROVIDER, (
            f"agente {name!r} no usa el provider local '{EXPECTED_PROVIDER}' "
            f"ni el cloud '{EXPECTED_CLOUD_PROVIDER}': {model!r}"
        )
        assert _model_name(model) in declared, (
            f"agente {name!r} apunta a un modelo no declarado: {model!r}"
        )


def test_no_stale_ollama_provider() -> None:
    """No queda provider `ollama` ni el literal `localhost:11434`."""
    config = _read_config()
    raw_text = CONFIG_PATH.read_text(encoding="utf-8")

    assert STALE_PROVIDERS.isdisjoint(_provider_ids(config))
    assert STALE_BASE_URL_MARKER not in raw_text
    assert check_no_stale_ollama_provider(config) == []
    assert check_no_stale_base_url(raw_text) == []


def test_default_model_is_declared() -> None:
    """`model` es el oraculo cloud; el small es provider `llamacpp` declarado."""
    config = _read_config()

    assert check_default_model_is_declared(config) == []
    declared = _declared_models(config)
    assert _model_prefix(config.get("model")) == EXPECTED_CLOUD_PROVIDER
    assert _model_name(_small_model_ref(config)) in declared
    assert _model_prefix(_small_model_ref(config)) == EXPECTED_PROVIDER


def test_read_config_missing_file_raises(tmp_path: Path) -> None:
    """`_read_config` falla con mensaje WHAT+WHY+WHERE si el archivo no existe."""
    missing = tmp_path / "opencode.json"

    with pytest.raises(FileNotFoundError, match="WHAT.*WHY.*WHERE") as exc_info:
        _read_config(missing)

    assert str(missing) in str(exc_info.value)


class TestCheckerRejectsMutations:
    """Mutation-style: mutaciones del baseline deben ser RECHAZADAS.

    Prueba que el checker no es un no-op (anti-greenwashing): si cualquiera de
    sus checks se neutraliza, el mutante sobrevive y el test adversarial falla.
    """

    def test_valid_baseline_passes(self) -> None:
        """El baseline valido (V2 nativo) produce cero violaciones."""
        config = _valid_config()

        assert check_local_config(config, raw_text=json.dumps(config)) == []

    def test_valid_baseline_v1_still_accepted(self) -> None:
        """Compatibilidad V1: una config en forma legada sigue validando."""
        config = _valid_config_v1()

        assert check_local_config(config, raw_text=json.dumps(config)) == []

    def test_rejects_unknown_provider_prefix(self) -> None:
        """(a) Prefijo de provider inexistente es rechazado."""
        config = _valid_config()
        config["model"] = f"ghost/{_model_name(EXPECTED_DEFAULT_MODEL)}"

        assert check_model_prefix(config)
        assert check_local_config(config)

    def test_rejects_missing_port_11434(self) -> None:
        """(b) baseURL sin puerto 11434 es rechazada."""
        config = _valid_config()
        config["providers"][EXPECTED_PROVIDER]["settings"]["baseURL"] = "http://127.0.0.1:9999/v1"

        assert check_base_url(config)
        assert check_local_config(config)

    def test_rejects_undeclared_model(self) -> None:
        """(c) Modelo por defecto no declarado es rechazado (prefijo valido)."""
        config = _valid_config()
        config["model"] = f"{EXPECTED_PROVIDER}/modelo-fantasma"

        assert check_model_prefix(config) == []
        assert check_default_model_is_declared(config)
        assert check_local_config(config)

    def test_rejects_stale_ollama_provider(self) -> None:
        """(d) Provider `ollama` residual es rechazado."""
        config = _valid_config()
        config["providers"]["ollama"] = {
            "package": "aisdk:@ai-sdk/openai-compatible",
            "settings": {"baseURL": f"{STALE_BASE_URL_MARKER}/v1"},
        }

        assert check_no_stale_ollama_provider(config)
        assert check_local_config(config)

    def test_rejects_stale_base_url_literal(self) -> None:
        """(d') Literal `localhost:11434` residual es rechazado."""
        config = _valid_config()
        stale_text = json.dumps(config) + f"  // {STALE_BASE_URL_MARKER}"

        assert check_no_stale_base_url(stale_text)
        assert check_local_config(config, raw_text=stale_text)
