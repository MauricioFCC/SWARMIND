<!-- GENERADO POR scripts/gen_docs_api.py — NO editar a mano. Regenerar con `python scripts/gen_docs_api.py`. -->

# API — `harness.orchestrator.instincts`

InstinctSystem — Comportamientos aprendidos para agentes (inspirado en ECC instincts).

## `Instinct`

Representa un instinto aprendido por un agente.

## `InstinctSystem`

Sistema de instintos para agentes autonomos.

### `learn(name: str, pattern: str, action: str, context: str = '') -> Instinct`

Registra un nuevo instinto en el sistema (idempotente por nombre).

### `recall(context: str) -> Instinct \| None`

Busca un instinto que coincida con el contexto dado.

### `get\_stats() -> dict[str, Any]`

Retorna estadisticas de uso del sistema de instintos.
