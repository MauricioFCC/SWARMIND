<!-- GENERADO POR scripts/gen_docs_api.py — NO editar a mano. Regenerar con `python scripts/gen_docs_api.py`. -->

# API — `harness.qa.agent`

L4 — AutonomousTestAgent: Ejecucion autonoma de tests con MCP.

## `AgentStatus(Enum)`

Estado operacional del agente autonomo.

## `TestResultStatus(Enum)`

Estado final de una ejecucion de test individual.

## `MCPCommand`

Comando estructurado del protocolo MCP para el agente.

## `SingleExecution`

Resultado de la ejecucion de un test individual.

## `AgentResult`

Resultado completo de la ejecucion del agente autonomo.

## `AutonomousTestAgent`

Agente autonomo de ejecucion de tests con protocolo MCP.

### `send\_mcp\_command(command: MCPCommand) -> dict[str, Any]`

Envia un comando estructurado MCP al contexto del agente.

**Parámetros:**

- `command`: Comando MCP a enviar.

**Retorna:** Respuesta del contexto MCP como diccionario.

**Lanza:**

- `TypeError`: Si command no es MCPCommand.

### `run(test\_files: list[str], parallel: bool = False, max\_workers: int \| None = None) -> AgentResult`

Ejecuta una lista de archivos de test de forma autonoma.

**Parámetros:**

- `test\_files`: Lista de rutas a archivos de test.
- `parallel`: Si True, ejecuta en paralelo (simulado).
- `max\_workers`: Workers maximos (usa self.\_max\_workers si None).

**Retorna:** AgentResult con el resumen completo de ejecucion.

**Lanza:**

- `ValueError`: Si test\_files esta vacio.
- `TypeError`: Si test\_files no es una lista.
