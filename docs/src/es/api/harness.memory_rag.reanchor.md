<!-- GENERADO POR scripts/gen_docs_api.py — NO editar a mano. Regenerar con `python scripts/gen_docs_api.py`. -->

# API — `harness.memory_rag.reanchor`

reanchor.py — Re-anclaje post-compaction (ADR-0070, frontera 2026).

### `build\_reanchor(principles: str, agent: str, skills: tuple[str, ...], task: str) -> str`

Renderiza el bloque condensado de re-anclaje post-compaction.

**Parámetros:**

- `principles`: Lineas N1 criticas (``CODE: regla`` por linea).
- `agent`: Nombre del agente activo (rol).
- `skills`: Skills activas en la sesion (hasta MAX\_SKILLS\_LISTED).
- `task`: Tarea en curso (se recorta a MAX\_TASK\_CHARS).

**Retorna:** Bloque ``<<RE-ANCHOR>>`` condensado listo para re-inyectar.

**Lanza:**

- `ValueError`: Si ``principles`` o ``agent`` estan vacios.

### `compact\_with\_reanchor(session\_text: str, principles: str, agent: str, skills: tuple[str, ...], task: str, budget\_ratio: float = SESSION\_BUDGET\_RATIO) -> tuple[str, str]`

Compacta la sesion y antepon el bloque de re-anclaje (SC-aware).

**Parámetros:**

- `session\_text`: Texto completo de la sesion a compactar.
- `principles`: Lineas N1 criticas (ver ``build\_reanchor``).
- `agent`: Agente activo.
- `skills`: Skills activas.
- `task`: Tarea en curso.
- `budget\_ratio`: Fraccion del texto a mantener.

**Retorna:** Tupla (texto\_compacto\_con\_bloque, bloque\_reanchor).

**Lanza:**

- `ValueError`: Si los argumentos obligatorios estan vacios.
