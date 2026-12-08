# Frontier Research — System design aplicado al harness (2026-12-08)

- **Entrada:** *Give Me 16 Minutes, I'll Give You 1000+ Hours of System Design
  Knowledge* (Eric Tech, 17:48) y el resto de material del canal `@EricWTech`.
- **Objetivo:** extraer los conceptos que cambian una decisión en SWARMIND
  (no copiar la charla).
- **Skill:** `frontier-engineering`.

## 1. Lecciones verificadas (transcripción)

| # | Lección | Idea | Aplicación en SWARMIND |
|---|---|---|---|
| 1 | Todo sistema es el mismo diagrama | request → app → DB → respuesta; se añaden cache, búsqueda, cola | El harness ya es eso: CLI → orquestador → RuscaDB → evidencia |
| 2 | Tres metas: reliable, scalable, maintainable | fiabilidad, escala y mantenibilidad tiran entre sí | `GATE`, `EDV`, `CLR`; el coste del fan-out se justifica por tarea |
| 3 | Por qué rompen: hardware, software, personas **+ código IA que parece correcto** | la taxonomía de causa cambia el triage | `failure_registry` tiene `failure_type`, **no** causa |
| 4 | Desplegar sin romper: staging, rollout gradual, rollback, monitoring | canary y vuelta atrás | `self_update` (ff-only, journal, audit) y gates; falta canary de prompts/skills |
| 5 | Escalar hacia fuera, no hacia arriba; colas y backpressure | bulkhead, límites, shed medido | `BoundedParallelExecutor` (ADR-0093) ya lo implementa |
| 6 | SQL vs NoSQL: cuenta los joins; dinero/tickets exactos → SQL | modelo relacional cuando hay invariantes | RuscaDB multi-modelo; catálogo y memoria usan SQL/relacional |
| 7 | Transacciones: ACID, concurrencia real | atomicidad, aislamiento, durabilidad | RuscaDB MVCC + WAL + commit por lote |
| 8 | Índices: reads ↑, writes ↓; indexa lo que buscas | diagnóstico de query lenta | índices de RuscaDB y `_index_governance` (opt-in); falta advisor de índice faltante |
| 9 | LSM vs B-tree + WAL | write-heavy vs read-heavy; durabilidad por log | motor RuscaDB (WAL + páginas); el harness no lo reimplementa |

`[UNVERIFIED]`: el título promete «11 conceptos» pero la transcripción
disponible cubre 9 lecciones (+ introducción); las dos restantes no se pudieron
leer y no se inventan.

## 2. Auditoría de cobertura (IDP)

| Concepto | Ya existe | Evidencia |
|---|---|---|
| Backpressure y shed | Sí | `harness/orchestrator/bounded_executor.py` (cola con tope, `ShedPolicy`, watchdog) |
| Rollback / anti-downgrade | Sí | `harness/self_update/` (ff-only, journal, audit) |
| Fallos tipados | Parcial | `FailureType` (runtime/test/lint/…) pero sin causa raíz de sistema |
| Idempotencia | Sí | `IDP` + `FailureRegistry` append-only |
| Transacciones | Sí (motor) | RuscaDB MVCC/WAL; `insert` con commit por lote |
| Índices | Sí (motor) | `create_index`, FTS, vector; gobernanza opt-in |
| Observabilidad | Sí | `LatencyWindow` p50/p95/p99, `failure_registry`, gates |

**Conclusión:** 7/9 conceptos ya están aplicados; el gap real y pequeño es la
**causa de sistema** en el registro de fallos (lección 3) y, a futuro, el canary
de cambios de prompts/skills (lección 4).

## 3. Hipótesis

| H | Hipótesis | Valor | Coste | Verificable | Veredicto |
|---|---|---|---|---|---|
| H1 | Añadir `CauseClass` (hardware/software/people/ai-code) a `FailureRecord` con default retrocompatible | Alto: triage y destilación por causa | Bajo (campo + enum) | Sí (roundtrip JSONL) | **Aceptada** |
| H2 | Canary de prompts/skills (rollout gradual con métricas) | Alto | Alto (infra de evaluación) | Difícil | **Aplazada** |
| H3 | Advisor de índice faltante en retrieval lento | Medio | Medio (heurística sobre latencia) | Parcial | **Aplazada** |
| H4 | Migrar el harness a LSM/B-tree propio | Nulo | Muy alto | — | **Rechazada** (RuscaDB ya lo resuelve) |

## 4. Diseño (H1)

```python
class CauseClass(str, Enum):
    HARDWARE = "hardware"
    SOFTWARE = "software"
    PEOPLE = "people"
    AI_CODE = "ai-code"

@dataclass(frozen=True)
class FailureRecord:
    ...
    cause_class: CauseClass = CauseClass.SOFTWARE
```

`from_dict` acepta registros viejos sin el campo (default `software`) y falla
con WHAT/WHY/WHERE ante un valor desconocido. `record()` lo normaliza desde
string. Coste: O(1) por escritura; +1 campo en el JSONL (compatible hacia atrás).

## 5. Fuentes

- https://www.youtube.com/watch?v=v3yiCJl77U8 (título y autor por oEmbed)
- https://sozai.app/transcript/system-design-knowledge-in-16-minutes/ (transcripción)
- https://www.youtube.com/@EricWTech/videos (canal)
- *Designing Data-Intensive Applications* (Kleppmann): citado por la charla;
  `[UNVERIFIED]` (libro no consultado en este ciclo).
