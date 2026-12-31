<!-- GENERADO POR scripts/gen_docs_api.py — NO editar a mano. Regenerar con `python scripts/gen_docs_api.py`. -->

# API — `harness.model_router.escalation_policy`

escalation\_policy.py — Escalado por verificacion (ADR-0102).

## `Verdict`

Resultado del verificador estructural.

## `EscalationDecision`

Decision de la politica de escalado (traza tipada).

### `verify\_structural(output: str, expect\_json: bool = False, min\_chars: int = MIN\_OUTPUT\_CHARS) -> Verdict`

Verificador barato: contenido real y (si aplica) JSON valido.

**Parámetros:**

- `output`: Texto generado por el modelo local.
- `expect\_json`: True si la tarea exige JSON parseable.
- `min\_chars`: Longitud minima aceptable.

**Retorna:** Verdict con ok=False si esta vacio, es enano, degenerado o JSON

**Retorna:** invalido cuando se esperaba JSON.

### `parse\_confidence(output: str) -> float \| None`

Extrae confianza verbalizada 0..1 del texto (None si no aparece).

**Parámetros:**

- `output`: Texto generado.

**Retorna:** Confianza en [0, 1] o None.

### `next\_tier(tier: str) -> str \| None`

Siguiente tier mas capaz en la escalera (None si ya es el tope).

**Parámetros:**

- `tier`: Tier actual ("fast", "quality", "coding", "reasoning").

**Retorna:** Tier superior, o None si `tier` es el ultimo (=> cloud).

### `decide(tier: str, output: str, expect\_json: bool = False, confidence\_threshold: float = VERBALIZED\_CONFIDENCE\_THRESHOLD) -> EscalationDecision`

Decide aceptar, escalar dentro de la flota o delegar a cloud.

**Parámetros:**

- `tier`: Tier que produjo la salida.
- `output`: Texto generado.
- `expect\_json`: True si la tarea exige JSON parseable.
- `confidence\_threshold`: Umbral de confianza verbalizada.

**Retorna:** EscalationDecision con accion, target\_tier y traza.
