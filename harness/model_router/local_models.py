"""local_models.py — fachada SSOT y render de la flota de modelos locales.

WHAT: re-exporta la API publica (y helpers historicos) de la SSOT de modelos
locales, ahora dividida en submodulos para mantener cada modulo por debajo
de 500 lineas: ``local_models_types`` (tipos/constantes),
``local_models_validation`` (carga/validacion), ``local_models_render``
(render puro y migracion opencode V1->V2) y ``local_models_targets``
(I/O de ``build/check/write_targets``).
WHY: ``local_models.py`` concentraba 1049 lineas; la fachada strangler
conserva intactos todos los imports ``from harness.model_router.local_models
import X`` y el acceso ``m.X`` mientras reduce el tamano por modulo.
WHERE: ``scripts/render_local_models.py`` (CLI) y su test
``harness/tests/test_render_local_models.py``.
"""

from __future__ import annotations

import json
import os
import re
from collections.abc import Mapping
from dataclasses import dataclass
from pathlib import Path
from typing import Any

import yaml

from harness.model_router.backend_config import GpuBudget, RamBudget
from harness.model_router.local_models_render import (
    _V1_ACTION_ALIASES,
    _local_ref,
    _model_entry_v1_to_v2,
    _opencode_model_entry,
    _permissions_from_v1,
    _provider_entry_v1_to_v2,
    _render_model_block,
    _resolve_agent_ref,
    dump_opencode_document,
    merge_opencode_document,
    migrate_opencode_v1_to_v2,
    render_llama_swap,
    render_opencode_provider,
)
from harness.model_router.local_models_targets import (
    _load_opencode_file,
    _render_opencode_file,
    build_targets,
    check_targets,
    write_targets,
)
from harness.model_router.local_models_types import (
    _SAFE_CTX_MAX,
    CLOUD_ALIAS,
    EXPECTED_CONCURRENCY,
    FALLBACK_VRAM_MB,
    HEALTH_CHECK_TIMEOUT,
    INCLUDE_ALIASES_IN_LIST,
    LLAMA_SWAP_HEADER,
    LOG_LEVEL,
    MAX_TTL_S,
    OPENCODE_NPM,
    OPENCODE_PACKAGE,
    OPENCODE_PROVIDER_NAME,
    RAM_BUDGET_MB,
    RAM_KV_FLAGS,
    RESERVED_TOKENS,
    ROLE_LABELS,
    SAFE_CTX_MAX,
    SAFE_CTX_MAX_RAM_KV,
    SSOT_PATH,
    TOOLLESS_ROLES,
    VRAM_BUDGET_MB,
    LocalBackend,
    LocalModel,
    LocalModelsConfig,
    OpencodeSSOT,
)
from harness.model_router.local_models_validation import (
    _ENV_TEMPLATE_RE,
    _check_agents_declared,
    _check_concurrency,
    _check_ctx_ceiling,
    _check_flota_ref,
    _check_prompt_window,
    _check_ram_safety,
    _check_smallest_model,
    _check_ttl,
    _check_unique_ids,
    _check_vram_safety,
    _err,
    _expand_path,
    _optional_int,
    _parse_aliases,
    _parse_backend,
    _parse_flags,
    _parse_model,
    _parse_opencode,
    _require_int,
    _require_mapping,
    _require_sequence,
    _require_str,
    footprint_mb,
    load_config,
    validate_config,
)

__all__ = [
    "CLOUD_ALIAS",
    "EXPECTED_CONCURRENCY",
    "FALLBACK_VRAM_MB",
    "HEALTH_CHECK_TIMEOUT",
    "INCLUDE_ALIASES_IN_LIST",
    "LLAMA_SWAP_HEADER",
    "LOG_LEVEL",
    "MAX_TTL_S",
    "OPENCODE_NPM",
    "OPENCODE_PACKAGE",
    "OPENCODE_PROVIDER_NAME",
    "RAM_BUDGET_MB",
    "RAM_KV_FLAGS",
    "RESERVED_TOKENS",
    "ROLE_LABELS",
    "SAFE_CTX_MAX",
    "SAFE_CTX_MAX_RAM_KV",
    "SSOT_PATH",
    "TOOLLESS_ROLES",
    "VRAM_BUDGET_MB",
    "_ENV_TEMPLATE_RE",
    "_SAFE_CTX_MAX",
    "_V1_ACTION_ALIASES",
    "Any",
    "GpuBudget",
    "LocalBackend",
    "LocalModel",
    "LocalModelsConfig",
    "Mapping",
    "OpencodeSSOT",
    "Path",
    "RamBudget",
    "_check_agents_declared",
    "_check_concurrency",
    "_check_ctx_ceiling",
    "_check_flota_ref",
    "_check_prompt_window",
    "_check_ram_safety",
    "_check_smallest_model",
    "_check_ttl",
    "_check_unique_ids",
    "_check_vram_safety",
    "_err",
    "_expand_path",
    "_load_opencode_file",
    "_local_ref",
    "_model_entry_v1_to_v2",
    "_opencode_model_entry",
    "_optional_int",
    "_parse_aliases",
    "_parse_backend",
    "_parse_flags",
    "_parse_model",
    "_parse_opencode",
    "_permissions_from_v1",
    "_provider_entry_v1_to_v2",
    "_render_model_block",
    "_render_opencode_file",
    "_require_int",
    "_require_mapping",
    "_require_sequence",
    "_require_str",
    "_resolve_agent_ref",
    "build_targets",
    "check_targets",
    "dataclass",
    "dump_opencode_document",
    "footprint_mb",
    "json",
    "load_config",
    "merge_opencode_document",
    "migrate_opencode_v1_to_v2",
    "os",
    "re",
    "render_llama_swap",
    "render_opencode_provider",
    "validate_config",
    "write_targets",
    "yaml",
]
