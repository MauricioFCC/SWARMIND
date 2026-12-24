<!-- GENERADO POR scripts/gen_docs_api.py — NO editar a mano. Regenerar con `python scripts/gen_docs_api.py`. -->

# API — `harness.complex_problems.attack`

Loop de ataque a problemas complejos (ciclo 11.17 — AlphaProof Nexus).

## `AttemptRecord`

Intento del loop: grant, gasto y si el candidato verifico.

## `AttackReport`

Reporte inmutable del ataque a un problema.

## `AttackLoop`

Loop determinista presupuesto x verificacion x monotonía (Nexus).

### `attack(problem\_id: str, statement: str, \*, required\_markers: Sequence[str] = (), max\_attempts: int = 3) -> AttackReport`

Ataca ``problem\_id`` hasta resolverlo, agotar presupuesto o rendirse.

**Parámetros:**

- `problem\_id`: Identificador estable del problema.
- `statement`: Enunciado formal (para el gate anti-malformalizacion).
- `required\_markers`: Marcadores que el statement real debe contener.
- `max\_attempts`: Intentos maximos (>= 1).

**Retorna:** AttackReport con historial de intentos y evidencia si resolvio.
