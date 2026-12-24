<!-- GENERADO POR scripts/gen_docs_api.py — NO editar a mano. Regenerar con `python scripts/gen_docs_api.py`. -->

# API — `harness.orchestrator.skill_collision_probe`

skill\_collision\_probe.py — Shadow test anti-colision de skills (ADR-0090).

## `CollisionCase`

Caso discriminante: query que debe rutear a un skill exacto.

## `Misroute`

Un misroute detectado.

## `ProbeReport`

Reporte del probe anti-colision.

### `probe\_collisions(cases: list[CollisionCase], router\_fn: Callable[[str], str]) -> ProbeReport`

Ejecuta el shadow test sobre los casos.

**Parámetros:**

- `cases`: Casos discriminantes.
- `router\_fn`: (query) -> skill ruteado.

**Retorna:** ProbeReport con misroutes (vacio = sin colision).
