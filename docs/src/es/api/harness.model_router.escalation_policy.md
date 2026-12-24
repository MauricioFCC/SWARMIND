<!-- GENERADO POR scripts/gen_docs_api.py — NO editar a mano. Regenerar con `python scripts/gen_docs_api.py`. -->

# API — `harness.model_router.escalation_policy`

escalation\_policy.py — Escalado por verificacion (ADR-0102).

## `Verdict`

Resultado del verificador estructural.

## `EscalationDecision`

Decision de la politica de escalado (traza tipada).

### `verify\_structural(output: str, expect\_json: bool = False, min\_chars: int = MIN\_OUTPUT\_CHARS) -> Verdict`

Verificador barato: contenido real y (si aplica) JSON valido.

### `parse\_confidence(output: str) -> float \| None`

Extrae confianza verbalizada 0..1 del texto (None si no aparece).

### `next\_tier(tier: str) -> str \| None`

Siguiente tier mas capaz en la escalera (None si ya es el tope).

### `decide(tier: str, output: str, expect\_json: bool = False, confidence\_threshold: float = VERBALIZED\_CONFIDENCE\_THRESHOLD) -> EscalationDecision`

Decide aceptar, escalar dentro de la flota o delegar a cloud.
