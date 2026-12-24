<!-- GENERADO POR scripts/gen_docs_api.py — NO editar a mano. Regenerar con `python scripts/gen_docs_api.py`. -->

# API — `harness.model_router.capability_profiles`

capability\_profiles.py — Routing por capacidades con calibracion (ADR-0086).

## `CapabilityProfile`

Perfil de capacidad de un modelo (inmutable; calibrate retorna copia).

### `score(weights: dict[str, float]) -> float`

Score ponderado por la tarea (dot(caps, weights) \* trust).

**Parámetros:**

- `weights`: Peso por dimension (del clasificador).

**Retorna:** Score >= 0 (comparable entre modelos).

### `calibrate(success: bool) -> CapabilityProfile`

Ajusta trust con EWMA 0.9/0.1 (veredicto del supervisor).

**Parámetros:**

- `success`: True si el veredicto fue positivo.

**Retorna:** Copia con trust actualizado.

## `RoutingDecision`

Decision de ruteo por capacidades.

### `classify\_task(task: str) -> dict[str, float]`

Clasifica la tarea en pesos por dimension (keywords, <5ms, sin LLM).

**Parámetros:**

- `task`: Descripcion (case-insensitive).

**Retorna:** Mapa dimension -> peso (0.0 si no matchea; vector denso).

### `route\_by\_capability(task: str, profiles: tuple[CapabilityProfile, ...], threshold: float = LOCAL\_CONFIDENCE) -> RoutingDecision`

Rutea por capacidades: mejor score, local si conf >= umbral.

**Parámetros:**

- `task`: Descripcion de la tarea.
- `profiles`: Perfiles candidatos.
- `threshold`: Umbral de confianza local.

**Retorna:** RoutingDecision (model\_id o "cloud").

### `load\_profiles(yaml\_path: str \| Path \| None) -> tuple[CapabilityProfile, ...]`

Carga perfiles: builtin siempre + overrides del YAML local si existe.

**Parámetros:**

- `yaml\_path`: Ruta del YAML local (None = solo builtin).

**Retorna:** Tupla de perfiles (builtin + overrides aplicados).
