<!-- GENERADO POR scripts/gen_docs_api.py — NO editar a mano. Regenerar con `python scripts/gen_docs_api.py`. -->

# API — `harness.model_router.ollama_tiers_config`

Tipos, keywords y carga de configuracion de ``OllamaTierRouter``.

## `OllamaClient`

Stub transitorio de OllamaClient (API mínima, sin red).

### `is\_available() -> bool`

Ollama se considera no disponible sin el cliente real.

## `CapabilityTier(str, Enum)`

Nivel de capacidad del modelo local (patrón del usuario).

## `OllamaTierSpec`

Especificación de un tier: modelo Ollama, keep\_alive y auto\_pull.

### `is\_frontier\_only(task: str) -> bool`

Detecta si una tarea requiere modelo frontier (no delegar a local).

**Parámetros:**

- `task`: Descripcion de la tarea (case-insensitive).

**Retorna:** True si la tarea matchea FRONTIER\_ONLY (diseño/arquitectura/planning/

**Retorna:** síntesis/razonamiento/security audit/code review). "debugging" NO

**Retorna:** matchea (ADR-0069: debug va a CODING local).
