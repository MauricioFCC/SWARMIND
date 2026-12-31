<!-- GENERADO POR scripts/gen_docs_api.py — NO editar a mano. Regenerar con `python scripts/gen_docs_api.py`. -->

# API — `harness.orchestrator.coordinator_dispatch`

coordinator\_dispatch.py — Dispatch obligatorio del coordinador (ADR-0100).

## `DispatchPlan`

Plan de despacho inmutable por tarea.

### `dispatch(task: str, max\_skills: int = DEFAULT\_MAX\_SKILLS, oracle\_sample: bool = False, selector: AgentSelector \| None = None, bundler: SkillBundler \| None = None) -> DispatchPlan`

Resuelve el despacho obligatorio de una tarea.

**Parámetros:**

- `task`: Descripcion (no vacia).
- `max\_skills`: Tope de skills (>= 1).
- `oracle\_sample`: True si toco muestreo del oraculo 1%.
- `selector`: AgentSelector inyectable (tests).
- `bundler`: SkillBundler inyectable (tests).

**Retorna:** DispatchPlan frozen.

**Lanza:**

- `ValueError`: Si la tarea esta vacia o max\_skills < 1.
