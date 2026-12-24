<!-- GENERADO POR scripts/gen_docs_api.py — NO editar a mano. Regenerar con `python scripts/gen_docs_api.py`. -->

# API — `harness.security.governance`

governance — Las cuatro preguntas de gobernanza de agentes IA.

## `IncidentProcedure`

Procedimiento de respuesta a incidentes (pregunta 4).

## `GovernanceDecisionRecord`

Registro de una decisión de gobernanza (pregunta 2 / patrón BTR).

## `FourQuestionsReport`

Resultado del chequeo de las cuatro preguntas.

## `AgentGovernanceBoard`

Tablero de gobernanza: capacidades operativas, no políticas.

### `register\_kill\_switch(target\_name: str, stop\_fn: KillSwitch) -> None`

Registra el mecanismo de pausa de un agente/sistema.

### `register\_monitor(callback: MonitorCallback) -> None`

Registra un monitor que recibirá todos los eventos.

### `register\_incident\_procedure(procedure: IncidentProcedure) -> None`

Registra el procedimiento de respuesta a incidentes.

### `pause(target\_name: str, rationale: str, confidence: float = 1.0) -> bool`

Pausa un agente vía su kill-switch y audita la decisión.

### `record\_decision(action: str, chosen: str, rationale: str, confidence: float) -> GovernanceDecisionRecord`

Registra una decisión con su rationale (patrón BTR).

### `emit\_event(event\_name: str, payload: dict[str, Any]) -> None`

Propaga un evento a todos los monitores registrados.

### `run\_four\_questions() -> FourQuestionsReport`

Evalúa las cuatro preguntas sobre las capacidades registradas.
