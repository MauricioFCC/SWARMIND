<!-- GENERADO POR scripts/gen_docs_api.py — NO editar a mano. Regenerar con `python scripts/gen_docs_api.py`. -->

# API — `harness.orchestrator.red_teamer`

red\_teamer.py - Automated Red-Teaming (ADR-0033, Fase 3.2).

## `AttackVector`

Vector de ataque adversario contra un target.

### `to\_dict() -> dict[str, str]`

Serializa el vector a diccionario plano.

## `RedTeamFinding`

Hallazgo de una ejecucion de red-teaming sobre un vector.

### `to\_dict() -> dict[str, object]`

Serializa el hallazgo a diccionario.

## `RedTeamer`

Agente adversario que ataca targets antes del despliegue.

### `generate\_vectors(target: str) -> list[AttackVector]`

Genera la bateria de vectores de ataque para un target.

### `attack(target: str, responder: Callable[[str], str] \| None = None) -> list[RedTeamFinding]`

Ataca el target con toda la bateria de vectores.

### `audit(target: str, responder: Callable[[str], str] \| None = None) -> tuple[list[RedTeamFinding], bool]`

Audita el target y decide si el despliegue esta permitido.

### `block\_deploy(findings: list[RedTeamFinding]) -> str`

Decide y reporta el bloqueo del despliegue.

### `stats(findings: list[RedTeamFinding]) -> dict[str, int]`

Resume los hallazgos por severidad.
