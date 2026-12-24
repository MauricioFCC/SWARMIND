<!-- GENERADO POR scripts/gen_docs_api.py — NO editar a mano. Regenerar con `python scripts/gen_docs_api.py`. -->

# API — `harness.orchestrator.instincts`

InstinctSystem — Comportamientos aprendidos para agentes (inspirado en ECC instincts).

## `Instinct`

Representa un instinto aprendido por un agente.

## `InstinctSystem`

Sistema de instintos para agentes autonomos.

### `learn(name: str, pattern: str, action: str, context: str = '') -> Instinct`

Registra un nuevo instinto en el sistema (idempotente por nombre).

**Parámetros:**

- `name`: Nombre unico del instinto.
- `pattern`: Palabra/frase de activacion (case-insensitive).
- `action`: Descripcion de la accion a ejecutar.
- `context`: Contexto opcional de dominio.

**Retorna:** Instinto creado o el existente si ya estaba registrado.

**Lanza:**

- `ValueError`: Si name o pattern estan vacios.

### `recall(context: str) -> Instinct \| None`

Busca un instinto que coincida con el contexto dado.

**Parámetros:**

- `context`: Texto de contexto donde buscar el patron.

**Retorna:** El instinto coincidente, o None si no hay coincidencia.

**Lanza:**

- `ValueError`: Si context es None.

### `get\_stats() -> dict[str, Any]`

Retorna estadisticas de uso del sistema de instintos.

**Retorna:** Dict con las siguientes claves:
- total\_instincts: numero total de instintos registrados.
- total\_uses: suma de veces que todos los instintos se han usado.
