<!-- GENERADO POR scripts/gen_docs_api.py — NO editar a mano. Regenerar con `python scripts/gen_docs_api.py`. -->

# API — `harness.orchestrator.fanout_gate`

fanout\_gate.py — Anti-sobre-descomposicion (ADR-0075).

## `FanoutDecision(enum.Enum)`

Decision del gate (enum inmutable).

### `should\_fanout(baseline\_success: float, force: bool = False) -> FanoutDecision`

Decide si el fan-out multi-agente vale la pena.

**Parámetros:**

- `baseline\_success`: Success rate del probe single-agent (1 pasada),
en [0, 1].
- `force`: True fuerza FANOUT aunque el baseline sea fuerte (escape
hatch del operador).

**Retorna:** FanoutDecision.FANOUT si el baseline es debil (< umbral) o force;

**Retorna:** FanoutDecision.SINGLE si el baseline ya es fuerte.

**Lanza:**

- `ValueError`: Si baseline\_success no esta en [0, 1] (WHAT+WHY+WHERE).
