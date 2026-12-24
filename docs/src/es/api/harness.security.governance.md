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

**Parámetros:**

- `target\_name`: Nombre del agente o sistema pausable.
- `stop\_fn`: Callable que lo detiene; True si se detuvo.

### `register\_monitor(callback: MonitorCallback) -> None`

Registra un monitor que recibirá todos los eventos.

**Parámetros:**

- `callback`: Callable ``(event\_name, payload)``.

### `register\_incident\_procedure(procedure: IncidentProcedure) -> None`

Registra el procedimiento de respuesta a incidentes.

**Parámetros:**

- `procedure`: Procedimiento con owner, runbook y portavoz.

### `pause(target\_name: str, rationale: str, confidence: float = 1.0) -> bool`

Pausa un agente vía su kill-switch y audita la decisión.

**Parámetros:**

- `target\_name`: Nombre del agente/sistema a pausar.
- `rationale`: Motivo de la pausa (prueba de defensa).
- `confidence`: Confianza en la decisión [0.0, 1.0].

**Retorna:** True si el kill-switch detuvo el objetivo.

**Lanza:**

- `KeyError`: Si el objetivo no tiene kill-switch registrado.

### `record\_decision(action: str, chosen: str, rationale: str, confidence: float) -> GovernanceDecisionRecord`

Registra una decisión con su rationale (patrón BTR).

**Parámetros:**

- `action`: Acción ejecutada.
- `chosen`: Elección concreta.
- `rationale`: Justificación obligatoria.
- `confidence`: Confianza declarada [0.0, 1.0].

**Retorna:** El registro inmutable creado.

**Lanza:**

- `ValueError`: Si ``rationale`` está vacío o la confianza sale de
rango: una decisión sin justificación no es defendible.

### `emit\_event(event\_name: str, payload: dict[str, Any]) -> None`

Propaga un evento a todos los monitores registrados.

**Parámetros:**

- `event\_name`: Nombre del evento.
- `payload`: Datos asociados al evento.

### `run\_four\_questions() -> FourQuestionsReport`

Evalúa las cuatro preguntas sobre las capacidades registradas.

**Retorna:** Reporte con el veredicto por pregunta y sus detalles.
