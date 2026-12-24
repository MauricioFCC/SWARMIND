<!-- GENERADO POR scripts/gen_docs_api.py — NO editar a mano. Regenerar con `python scripts/gen_docs_api.py`. -->

# API — `harness.reverse_engineering.target_router`

target\_router.py — enruta un target de RE a la herramienta correcta (REA).

## `ReRoute`

Decision de enrutamiento REA para un target.

### `to\_dict() -> dict[str, object]`

Serializa la decision a un dict plano (JSON-friendly).

**Retorna:** Dict con todos los campos del enrutamiento.

### `detect\_target\_type(target: str, sample: bytes \| None = None, hint: str \| None = None) -> tuple[str, float, str]`

Detecta el tipo de target por URL, extension y magic bytes.

**Parámetros:**

- `target`: Ruta o URL del artefacto.
- `sample`: Primeros bytes (si es ``None`` se leen del disco best-effort).
- `hint`: Pista explicita del operador (``dotnet``/``javascript``/...).

**Retorna:** Tupla ``(tipo, confianza, why)``.

### `route(target: str, \*, authorized: bool, hint: str \| None = None, sample: bytes \| None = None, env: Mapping[str, str] \| None = None) -> ReRoute`

Enruta un target a la herramienta RE correcta (con guardrail etico).

**Parámetros:**

- `target`: Ruta o URL del artefacto a analizar.
- `authorized`: True solo si el target es propio o hay autorizacion escrita
(guardrail etico HARD del skill ``reverse-engineering``).
- `hint`: Pista explicita del operador cuando el magic es ambiguo.
- `sample`: Primeros bytes (DI/test); ``None`` los lee del disco.
- `env`: Entorno (DI/test) para ``REA\_ANALYSIS\_PROVIDER``.

**Retorna:** ``ReRoute`` con la decision. Si ``authorized`` es False, o el tipo es

**Retorna:** ``unknown``, devuelve ``allowed=False`` con el motivo (nunca adivina).
