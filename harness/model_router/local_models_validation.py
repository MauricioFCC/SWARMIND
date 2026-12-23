"""Carga y validacion de la SSOT de modelos locales.

WHAT: parsea ``local_models.yaml`` a las dataclasses tipadas y aplica las
invariantes de la flota (flags referenciados, ids unicos, techos de contexto,
margen VRAM/RAM, agentes declarados).
WHY: una SSOT invalida o insegura debe fallar al cargar con errores
accionables (WHAT+WHY+WHERE) antes de renderizar artefactos derivados.
WHERE: submodulo de ``harness/model_router/local_models.py`` (fachada).
"""

from __future__ import annotations

import os
import re
from collections.abc import Mapping
from pathlib import Path
from typing import Any

import yaml

from harness.model_router.backend_config import RamBudget
from harness.model_router.local_models_types import (
    CLOUD_ALIAS,
    EXPECTED_CONCURRENCY,
    FALLBACK_VRAM_MB,
    MAX_TTL_S,
    RAM_KV_FLAGS,
    RESERVED_TOKENS,
    SAFE_CTX_MAX,
    SSOT_PATH,
    TOOLLESS_ROLES,
    VRAM_BUDGET_MB,
    LocalBackend,
    LocalModel,
    LocalModelsConfig,
    OpencodeSSOT,
)

# ---------------------------------------------------------------------------
# Carga y validacion
# ---------------------------------------------------------------------------


def load_config(path: Path = SSOT_PATH) -> LocalModelsConfig:
    """Carga y valida la SSOT desde disco.

    Args:
        path: Ruta del YAML de la SSOT.

    Returns:
        La configuracion tipada y validada.

    Raises:
        TypeError: Si el documento de la SSOT no es un mapping.
        ValueError: Si el archivo no existe, no es YAML valido o viola las
            invariantes de la SSOT (WHAT+WHY+WHERE).
    """
    if not path.exists():
        raise ValueError(
            f"WHAT: SSOT ausente en {path}. "
            "WHY: sin local_models.yaml no hay fuente para renderizar. "
            f"WHERE: local_models.load_config ({path})"
        )
    raw = _read_ssot_yaml(path)
    return validate_config(raw)


def _read_ssot_yaml(path: Path) -> Mapping[str, Any]:
    """Lee el YAML de la SSOT y exige que sea un mapping.

    Args:
        path: Ruta existente del YAML.

    Returns:
        Documento parseado como Mapping.

    Raises:
        ValueError: Si el YAML es invalido.
        TypeError: Si el documento no es un mapping.
    """
    try:
        raw = yaml.safe_load(path.read_text(encoding="utf-8"))
    except yaml.YAMLError as exc:
        raise ValueError(
            f"WHAT: YAML invalido en {path} ({exc}). "
            "WHY: la SSOT debe parsear como mapping. "
            f"WHERE: local_models.load_config ({path})"
        ) from exc
    if not isinstance(raw, Mapping):
        raise TypeError(
            f"WHAT: la SSOT no es un mapping ({type(raw).__name__}). "
            "WHY: se esperaba un documento con backend/flags/models/opencode. "
            f"WHERE: local_models.load_config ({path})"
        )
    return raw


def validate_config(raw: Mapping[str, Any]) -> LocalModelsConfig:
    """Construye y valida la config desde el mapping crudo de la SSOT.

    Args:
        raw: Documento YAML ya parseado.

    Returns:
        La configuracion tipada y validada.

    Raises:
        ValueError: Si falta un campo, un ``flags`` referenciado no existe,
            un ``file`` esta vacio, hay ids duplicados o se viola el margen
            de seguridad VRAM/ctx (WHAT+WHY+WHERE).
    """
    backend = _parse_backend(_require_mapping(raw, "backend"))
    flags = _parse_flags(_require_mapping(raw, "flags"))
    values = _parse_config_scalars(raw, RamBudget.from_env())
    models = tuple(
        _parse_model(entry, flags, values["reserved"])
        for entry in _require_sequence(raw, "models")
    )
    _run_checks(models, values)
    opencode = _parse_opencode(_require_mapping(raw, "opencode"), models)
    _check_agents_declared(opencode, models)
    _check_smallest_model(opencode, models)
    return _build_config(raw, backend, flags, values, models, opencode)


def _parse_config_scalars(raw: Mapping[str, Any], ram: RamBudget) -> dict[str, int]:
    """Parsea los escalares numéricos de la SSOT con defaults por entorno.
    Args:
        raw: Documento YAML ya parseado.
        ram: Presupuesto RAM resuelto del entorno.
    Returns:
        Mapa de campos numéricos de configuración.
    """
    return {
        "reserved": _optional_int(raw, "reserved_tokens", RESERVED_TOKENS),
        "budget": _optional_int(raw, "vram_budget_mb", VRAM_BUDGET_MB),
        "ram_budget": _optional_int(raw, "ram_budget_mb", ram.budget_mb),
        "safe_max": _optional_int(raw, "safe_ctx_max", SAFE_CTX_MAX),
        "margin": _optional_int(raw, "safety_margin_mb", ram.margin_mb),
        "concurrency": _optional_int(raw, "concurrency_limit", EXPECTED_CONCURRENCY),
        "default_ttl": _require_int(raw, "default_ttl"),
        "safe_max_ram_kv": ram.safe_ctx_max_ram_kv,
    }


def _run_checks(models: tuple[LocalModel, ...], values: dict[str, int]) -> None:
    """Ejecuta in-place las invariantes de la flota en orden.
    Args:
        models: Modelos parseados.
        values: Escalares numéricos de la configuración.
    """
    _check_unique_ids(models)
    _check_concurrency(values["concurrency"])
    _check_ttl(values["default_ttl"])
    _check_ctx_ceiling(models, values["safe_max"], values["safe_max_ram_kv"])
    _check_prompt_window(models, values["reserved"])
    _check_vram_safety(models, values["margin"], values["budget"])
    _check_ram_safety(models, values["margin"], values["ram_budget"])


def _build_config(
    raw: Mapping[str, Any], backend: LocalBackend, flags: dict[str, str],
    values: dict[str, int], models: tuple[LocalModel, ...], opencode: OpencodeSSOT,
) -> LocalModelsConfig:
    """Construye ``LocalModelsConfig`` validado con los bloques parseados.
    Args:
        raw: Documento YAML crudo (para ``default_ctx``).
        backend: Bloque backend parseado.
        flags: Bloque flags parseado.
        values: Escalares numéricos de la configuración.
        models: Modelos parseados.
        opencode: Bloque opencode parseado.
    Returns:
        Configuración tipada y validada.
    """
    return LocalModelsConfig(
        backend=backend, flags=flags,
        default_ctx=_require_int(raw, "default_ctx"),
        default_ttl=values["default_ttl"],
        models=models,
        opencode=opencode,
        concurrency_limit=values["concurrency"],
        safety_margin_mb=values["margin"],
        reserved_tokens=values["reserved"],
        vram_budget_mb=values["budget"],
        safe_ctx_max=values["safe_max"],
        ram_budget_mb=values["ram_budget"],
    )


def _err(what: str, why: str) -> ValueError:
    """Construye un ValueError accionable (WHAT+WHY+WHERE)."""
    return ValueError(f"WHAT: {what}. WHY: {why}. WHERE: local_models.validate_config")


#: Plantilla ``${VAR}`` aceptada en rutas de la SSOT (portable multi-SO).
_ENV_TEMPLATE_RE = re.compile(r"\$\{([A-Za-z_][A-Za-z0-9_]*)\}")


def _expand_path(value: str, context: str) -> str:
    """Resuelve plantillas ``${VAR}`` de entorno en rutas de la SSOT.

    Permite una SSOT portable (Windows/macOS/Linux): se declara
    ``${SWARMIND_LLAMA_DIR}/bin/llama-server`` y cada maquina aporta su raiz
    via variable de entorno. Si la variable no esta definida, se conserva la
    plantilla literal (fail-soft: no rompe la carga sin env; el render queda
    pendiente de resolver en la maquina destino).

    Args:
        value: Valor crudo de la SSOT (puede contener ``${VAR}``).
        context: Contexto del campo (backend/model <id>) para errores.

    Returns:
        Ruta con las plantillas resueltas via ``os.environ``.
    """
    return _ENV_TEMPLATE_RE.sub(
        lambda m: os.getenv(m.group(1), m.group(0)), value
    )


def _require_mapping(raw: Mapping[str, Any], key: str) -> Mapping[str, Any]:
    """Devuelve ``raw[key]`` como mapping o lanza (WHAT+WHY+WHERE)."""
    value = raw.get(key)
    if not isinstance(value, Mapping):
        raise _err(f"'{key}' ausente o no es mapping (got {type(value).__name__})", "estructura requerida")
    return value


def _require_sequence(raw: Mapping[str, Any], key: str) -> list[Any]:
    """Devuelve ``raw[key]`` como lista no vacia o lanza (WHAT+WHY+WHERE)."""
    value = raw.get(key)
    if not isinstance(value, (list, tuple)) or not value:
        raise _err(f"'{key}' ausente o vacio", "se requiere una lista no vacia")
    return list(value)


def _require_str(raw: Mapping[str, Any], key: str, context: str) -> str:
    """Devuelve ``raw[key]`` como string no vacio o lanza (WHAT+WHY+WHERE)."""
    value = raw.get(key)
    if not isinstance(value, str) or not value.strip():
        raise _err(f"'{key}' ausente o vacio en {context}", "campo obligatorio")
    return value


def _require_int(raw: Mapping[str, Any], key: str) -> int:
    """Devuelve ``raw[key]`` como entero positivo o lanza (WHAT+WHY+WHERE)."""
    value = raw.get(key)
    if not isinstance(value, int) or isinstance(value, bool) or value <= 0:
        raise _err(f"'{key}' invalido ({value!r})", "debe ser entero positivo")
    return value


def _optional_int(raw: Mapping[str, Any], key: str, default: int) -> int:
    """Devuelve ``raw[key]`` o el defecto si ausente (valida si presente)."""
    value = raw.get(key, default)
    if not isinstance(value, int) or isinstance(value, bool) or value <= 0:
        raise _err(f"'{key}' invalido ({value!r})", "debe ser entero positivo")
    return value


def _parse_backend(raw: Mapping[str, Any]) -> LocalBackend:
    """Parsea el bloque ``backend`` a ``LocalBackend``."""
    return LocalBackend(
        server_exe=_expand_path(_require_str(raw, "server_exe", "backend"), "backend"),
        host=_require_str(raw, "host", "backend"),
        port=_require_int(raw, "port"),
        swap_exe=_expand_path(_require_str(raw, "swap_exe", "backend"), "backend"),
        swap_config=_expand_path(_require_str(raw, "swap_config", "backend"), "backend"),
        start_port=_require_int(raw, "start_port"),
    )


def _parse_flags(raw: Mapping[str, Any]) -> dict[str, str]:
    """Parsea el bloque ``flags`` (nombre -> cadena no vacia)."""
    flags: dict[str, str] = {}
    for name, value in raw.items():
        if not isinstance(value, str) or not value.strip():
            raise _err(f"flag '{name}' vacio", "cada flags debe ser string no vacio")
        flags[str(name)] = value
    return flags


def _parse_model(entry: Any, flags: Mapping[str, str], reserved: int = RESERVED_TOKENS) -> LocalModel:
    """Parsea una entrada de ``models`` y valida flags y ventana de prompt."""
    if not isinstance(entry, Mapping):
        raise _err(f"entrada de modelo invalida ({entry!r})", "cada modelo debe ser mapping")
    model_id = _require_str(entry, "id", "model")
    flags_ref = _require_str(entry, "flags", f"model {model_id}")
    if flags_ref not in flags:
        raise _err(
            f"flags '{flags_ref}' no definido (modelo {model_id})",
            "la referencia debe existir en 'flags'",
        )
    ctx_value = _require_int(entry, "ctx")
    prompt_max = _optional_int(entry, "max_prompt_tokens", ctx_value - reserved)
    return LocalModel(
        id=model_id,
        file=_expand_path(_require_str(entry, "file", f"model {model_id}"), f"model {model_id}"),
        ctx=ctx_value,
        flags=flags_ref,
        role=_require_str(entry, "role", f"model {model_id}"),
        max_prompt_tokens=prompt_max,
        ram_mb=_optional_int(entry, "ram_mb", 0),
        aliases=_parse_aliases(entry),
        server_exe=_expand_path(str(entry["server_exe"]), f"model {model_id}")
        if entry.get("server_exe")
        else None,
        opencode=bool(entry.get("opencode", True)),
    )


def _parse_aliases(entry: Mapping[str, Any]) -> tuple[str, ...]:
    """Parsea ``aliases`` a tupla de strings (vacia si ausente/None)."""
    raw = entry.get("aliases", [])
    if raw is None:
        return ()
    if not isinstance(raw, (list, tuple)):
        raise _err(f"aliases no es lista ({raw!r})", "debe ser lista de strings")
    return tuple(str(item) for item in raw)


def _check_unique_ids(models: tuple[LocalModel, ...]) -> None:
    """Exige ids unicos en la flota (anti-colision de swap)."""
    seen: set[str] = set()
    for model in models:
        if model.id in seen:
            raise _err(f"id duplicado '{model.id}'", "los ids de la flota deben ser unicos")
        seen.add(model.id)


def _parse_opencode(raw: Mapping[str, Any], models: tuple[LocalModel, ...]) -> OpencodeSSOT:
    """Parsea el bloque ``opencode`` y valida sus referencias a la flota.

    ``model`` (default del runtime) puede ser el cloud_oracle (politica LOCAL
    TRIVIAL: el oraculo resuelve, el local atiende small_model); ``small_model``
    SIEMPRE debe ser un modelo local declarado.
    """
    ids = {model.id for model in models}
    cloud_oracle = _require_str(raw, "cloud_oracle", "opencode")
    model_id = _require_str(raw, "model", "opencode")
    small_id = _require_str(raw, "small_model", "opencode")
    if model_id != cloud_oracle:
        _check_flota_ref("model", model_id, ids)
    _check_flota_ref("small_model", small_id, ids)
    agents_raw = _require_mapping(raw, "agents")
    agents = {str(key): str(value) for key, value in agents_raw.items()}
    return OpencodeSSOT(
        provider=_require_str(raw, "provider", "opencode"),
        base_url=_require_str(raw, "base_url", "opencode"),
        model=model_id,
        small_model=small_id,
        cloud_oracle=cloud_oracle,
        agents=agents,
    )


def _check_flota_ref(field: str, model_id: str, ids: set[str]) -> None:
    """Exige que ``opencode.<field>`` apunte a un modelo de la flota."""
    if model_id not in ids:
        raise _err(
            f"opencode.{field}={model_id!r} no esta en la flota",
            "debe apuntar a un modelo declarado",
        )


def footprint_mb(model_id: str) -> int | None:
    """Huella VRAM estimada de un modelo (fleet_manifest o fallback)."""
    try:
        from harness.model_router import fleet_manifest as _fleet
    except ImportError:
        _fleet = None  # type: ignore[assignment]
    if _fleet is not None:
        entry = _fleet.model_entry(model_id)
        if entry is not None:
            return int(entry.vram_mb)
    value = FALLBACK_VRAM_MB.get(model_id)
    return int(value) if value is not None else None


def _check_concurrency(concurrency: int) -> None:
    """Exige seriado (1 inferencia a la vez; anti-encolado)."""
    if concurrency != EXPECTED_CONCURRENCY:
        raise _err(
            f"concurrency_limit={concurrency} != {EXPECTED_CONCURRENCY}",
            "la flota va seriada en 8GB (2 encolaba y saturaba VRAM)",
        )


def _check_ttl(default_ttl: int) -> None:
    """Exige TTL corto para liberar VRAM rapido (<=180s)."""
    if default_ttl > MAX_TTL_S:
        raise _err(
            f"default_ttl={default_ttl} > {MAX_TTL_S}",
            "el TTL largo retiene VRAM y bloquea el swap",
        )


def _check_ctx_ceiling(models: tuple[LocalModel, ...], safe_max: int, safe_max_ram_kv: int) -> None:
    """Rechaza ctx sobre el techo seguro, segun DONDE vive la KV cache.

    WHY: el techo de 36864 existe porque la KV cache en VRAM dispara TDR en
    8 GB con WDDM (40960 lo causo). Los perfiles de `RAM_KV_FLAGS` mueven la
    KV a RAM con `-nkvo`: ahi ese limite no aplica, lo pone la RAM del equipo
    (`safe_max_ram_kv`, seteable por ``SWARMIND_SAFE_CTX_MAX_RAM_KV``).
    """
    for model in models:
        tope = safe_max_ram_kv if model.flags in RAM_KV_FLAGS else safe_max
        if model.ctx > tope:
            raise _err(
                f"ctx={model.ctx} > techo={tope} (modelo {model.id}, perfil {model.flags})",
                "el KV en VRAM dispara TDR en 8GB con WDDM; para contextos mayores "
                "usa el perfil CAPACITY (mueve el KV a RAM con -nkvo)",
            )


def _check_prompt_window(models: tuple[LocalModel, ...], reserved: int) -> None:
    """Exige prompt que quepa (ctx - reserved >= 1 y coherente)."""
    for model in models:
        usable = model.ctx - reserved
        if usable < 1:
            raise _err(
                f"ctx={model.ctx} - reserved={reserved} < 1 (modelo {model.id})",
                "el prompt debe caber en la ventana util",
            )
        if model.max_prompt_tokens != usable:
            raise _err(
                f"max_prompt_tokens={model.max_prompt_tokens} != {usable} (modelo {model.id})",
                "debe ser ctx - reserved_tokens para que el prompt quepa",
            )


def _check_vram_safety(models: tuple[LocalModel, ...], margin: int, budget: int) -> None:
    """Rechaza config insegura (huella + margen > presupuesto)."""
    for model in models:
        footprint = footprint_mb(model.id)
        if footprint is None:
            raise _err(
                f"modelo {model.id!r} sin huella VRAM conocida",
                "sin huella no se puede verificar el margen de seguridad",
            )
        if footprint + margin > budget:
            raise _err(
                f"huella={footprint} + margen={margin} > {budget} (modelo {model.id})",
                "la flota no puede saturar los 8GB ni con un modelo residente",
            )


def _check_ram_safety(models: tuple[LocalModel, ...], margin: int, budget: int) -> None:
    """Rechaza config que pueda volcar RAM (anti-OOM/cuelgue del sistema).

    Con CAPACITY (-nkvo) el KV cache vive en RAM del sistema: cada modelo debe
    declarar ``ram_mb`` (pesos + KV) y ``ram_mb + margen <= budget`` (16GB con
    margen). Un modelo sin ``ram_mb`` es rechazado (fail-fast: medir y declarar).
    """
    for model in models:
        if model.ram_mb <= 0:
            raise _err(
                f"modelo {model.id!r} sin huella RAM (ram_mb)",
                "con CAPACITY/-nkvo el KV vive en RAM; medir con bench_profiles "
                "y declarar ram_mb para verificar el margen anti-volcado",
            )
        if model.ram_mb + margin > budget:
            raise _err(
                f"ram_mb={model.ram_mb} + margen={margin} > {budget} "
                f"(modelo {model.id}, perfil {model.flags})",
                "el KV en RAM + pesos no debe arriesgar un volcado/OOM del sistema",
            )


def _check_agents_declared(oc: OpencodeSSOT, models: tuple[LocalModel, ...]) -> None:
    """Exige agentes locales sobre modelos declarados (u oraculo cloud)."""
    ids = {model.id for model in models}
    for name, ref in oc.agents.items():
        if ref in (CLOUD_ALIAS, oc.cloud_oracle):
            continue
        short = ref.split("/", 1)[-1] if "/" in ref else ref
        if short not in ids:
            raise _err(
                f"agent {name}={ref!r} no declarado",
                "los agentes locales deben apuntar a modelos de la flota",
            )


def _check_smallest_model(oc: OpencodeSSOT, models: tuple[LocalModel, ...]) -> None:
    """Exige small_model entre los chats locales (politica LOCAL TRIVIAL).

    Antes "el mas pequeno por VRAM"; ahora el adecuado para tareas triviales
    con calidad (benchmark data/signals: phi-4-mini gana al 3B). Cualquier
    chat local expuesto es valido; el oraculo cloud nunca es small_model.
    """
    chats = [m for m in models if m.role not in TOOLLESS_ROLES and m.opencode]
    if not chats:
        return
    if oc.small_model not in {m.id for m in chats}:
        raise _err(
            f"small_model={oc.small_model!r} no es un chat local {sorted(m.id for m in chats)}",
            "small_model debe ser un modelo local de chat (trivial); el oraculo no cuenta",
        )

