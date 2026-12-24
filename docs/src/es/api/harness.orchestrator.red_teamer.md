<!-- GENERADO POR scripts/gen_docs_api.py — NO editar a mano. Regenerar con `python scripts/gen_docs_api.py`. -->

# API — `harness.orchestrator.red_teamer`

red\_teamer.py - Automated Red-Teaming (ADR-0033, Fase 3.2).

## `AttackVector`

Vector de ataque adversario contra un target.

### `to\_dict() -> dict[str, str]`

Serializa el vector a diccionario plano.

**Retorna:** Diccionario con attack\_type, payload y target.

## `RedTeamFinding`

Hallazgo de una ejecucion de red-teaming sobre un vector.

### `to\_dict() -> dict[str, object]`

Serializa el hallazgo a diccionario.

**Retorna:** Diccionario con vulnerable, vector (anidado), severity,

**Retorna:** evidence y suggested\_pbt\_test.

## `RedTeamer`

Agente adversario que ataca targets antes del despliegue.

### `generate\_vectors(target: str) -> list[AttackVector]`

Genera la bateria de vectores de ataque para un target.

**Retorna:** Lista con vectores de prompt injection, malformed inputs,

**Retorna:** escalada de privilegios y edge cases extremos.

### `attack(target: str, responder: Callable[[str], str] \| None = None) -> list[RedTeamFinding]`

Ataca el target con toda la bateria de vectores.

**Parámetros:**

- `target`: Superficie a atacar; no puede ser vacia.
- `responder`: Funcion payload->respuesta; None usa determinista.

**Retorna:** Lista de hallazgos, uno por vector ejecutado.

**Lanza:**

- `ValueError`: Si target es vacio (WHAT/WHY/WHERE).

### `audit(target: str, responder: Callable[[str], str] \| None = None) -> tuple[list[RedTeamFinding], bool]`

Audita el target y decide si el despliegue esta permitido.

**Parámetros:**

- `target`: Superficie a atacar.
- `responder`: Funcion que recibe el payload y devuelve la respuesta.

**Retorna:** Tupla (findings, deploy\_allowed); deploy\_allowed es False si

**Retorna:** existe al menos un hallazgo vulnerable.

### `block\_deploy(findings: list[RedTeamFinding]) -> str`

Decide y reporta el bloqueo del despliegue.

**Parámetros:**

- `findings`: Hallazgos de la auditoria.

**Retorna:** Mensaje BLOQUEADO si hay hallazgos HIGH/CRITICAL; si no, APROBADO.

### `stats(findings: list[RedTeamFinding]) -> dict[str, int]`

Resume los hallazgos por severidad.

**Parámetros:**

- `findings`: Hallazgos de la auditoria.

**Retorna:** Diccionario con conteo por cada severidad (LOW..CRITICAL).
