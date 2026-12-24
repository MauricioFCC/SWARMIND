# Swiss Watch Pattern — Arquitectura de Coordinacion

El patron **Swiss Watch** es el modelo arquitectonico central de Swarmind. Toma su nombre de los relojes suizos: multiples engranajes (agentes) trabajando en perfecta coordinacion, impulsados por un mecanismo central (coordinator).

## Capas del Sistema

1. **`.opencode/`** — Cerebro SSOT: 26 perfiles de agente, 50 skills, 9 comandos y doctrina base.
2. **`harness/`** — Motor: orquestacion, memoria/RAG (RuscaDB local-first), hooks, seguridad Zero Trust, 694 modulos publicos documentados y 8.8k+ tests.
3. **`scripts/`** — Herramientas: instalacion, publish/propagacion, gates y generacion de docs.
4. **`docs/` + `Memory_Proyects/`** — Documentacion versionada y memoria central portable (RuscaDB / knowledge catalog).

Para la estructura detallada de archivos, ver [Agentes y Skills](../guide/agentes-y-skills.md#sistema-de-archivos).

## Diagrama de Flujo

```
Usuario -> Coordinator -> DifficultyRouter -> TaskPlanner -> DAG de Subtareas
                |                                                  |
          AgentBus (mensajeria)                       Nivel 0: Agentes en paralelo
                |                                                  |
          SessionContext                              Nivel 1: Ejecucion concurrente
                |                                                  |
          AdaptivePlanner                             Nivel N: Consolidacion
                |                                                  |
          Resultado Consolidado < - - - - - - - - - - - - - - - <
```

## Flujo de Ejecucion

1. **RECEIVE**: El coordinator recibe el mensaje del usuario
2. **ROUTE**: `DifficultyRouter` clasifica la complejidad (trivial -> very_complex, 5 niveles)
3. **PLAN**: `TaskPlanner` descompone en un DAG de subtareas con agentes asignados (11 templates)
4. **TRACK**: `SessionContext` preserva el estado entre iteraciones
5. **ADAPT**: `AdaptivePlanner` ajusta la estrategia segun el historial de ejecucion
6. **EXECUTE**: Los niveles independientes se ejecutan en paralelo (Fan-out/Fan-in)
7. **HEAL**: `SelfHealingContext` monitorea timeouts, estancamiento y circuit breakers
8. **CONSOLIDATE**: Los resultados se consolidan y presentan al usuario

## Agentes del Swiss Watch

| Agente | Rol | Se activa cuando |
|--------|-----|-----------------|
| **Coordinator** | Orquestador central | Siempre (punto de entrada unico) |
| **Builder** | Implementacion | Tareas tecnicas, codigo, APIs |
| **Scientist** | Investigacion | Papers, arquitectura, experimentos |
| **Guardian** | Calidad y seguridad | Tests, auditorias, compliance |
| **Evolve** | Auto-mejora | Optimizacion, evolucion del sistema |

## Dynamic Scaling

El sistema ajusta el numero de agentes segun la complejidad de la tarea. El `DifficultyRouter` usa 5 heuristicas:

- Longitud del mensaje
- Cantidad de entidades/verbos tecnicos
- Keywords de alta complejidad
- Cantidad de dominios involucrados
- Ambiguedad o requisitos implicitos

El `AdaptivePlanner` complementa ajustando segun historial de exito/fracaso (tasa de fallo >50% -> re-planifica).

| Complejidad | Agentes | Descripcion |
|-------------|---------|-------------|
| Trivial | 1 | Respuesta directa del coordinator |
| Simple | 2 | Coordinator + 1 especialista |
| Moderate | 3-4 | Coordinator + 2-3 especialistas |
| Complex | 5-7 | Multi-agente con 2 niveles |
| Very Complex | 8-11 | Multi-agente con 3+ niveles |

Las **estrategias de planificacion** disponibles estan documentadas en [Dynamic Scaling — Estrategias](dynamic-scaling.md#estrategias-de-planificacion).

## Beneficios

- **Aislamiento**: Cada agente opera independientemente
- **Escalabilidad**: Se pueden agregar agentes sin modificar la arquitectura
- **Resiliencia**: Si un agente falla, los demas continuan
- **Paralelismo**: Niveles independientes se ejecutan simultaneamente
- **Trazabilidad**: Cada decision queda registrada en el SessionContext
- **Delegacion local (flota Ollama 2026)**: tareas simples/RAG/vision se resuelven con
  la flota local (`Qwen3.5-4B`, `MiMo-V2.6-Distill-Qwen-9B`, `JackOD-9B-Coder`,
  `Ornith-1.5-9B`, `qwen3-embedding:0.6b`, `qwen3-vl:4b`;
  SSOT en `model_router/fleet_manifest.py`, ventana 16K por servidor) — 0 tokens
  cloud (TKN), con degradacion automatica a cloud si Ollama no esta disponible

## Modulos recientes (2026-08-18)

| Modulo | Ruta | Proposito |
|--------|------|-----------|
| **doc_converter** | `harness/memory_rag/doc_converter.py` | anydoc: Protocol `DocumentConverter` + `AnyDocConverter` (lazy, `firecrawl-anydoc>=0.1.9`), `DOC_EXTENSIONS` (21 extensiones), `DocumentConversionError(path, reason)` |
| **doc_ingester** | `harness/memory_rag/doc_ingester.py` | `DocumentChunker` con `converter` inyectado (DI, default `AnyDocConverter`), `_EXTENSION_TIPO` ampliado (documento/presentacion/hoja_calculo/datos_tabulares), conversion binarios → Markdown antes de chunkear |
| **session_replay** | `harness/observability/session_replay.py` | `SessionReplay` reproduce sesiones grabadas (export markdown/json) + `SessionNotFoundError` |
| **registry (plugins)** | `harness/plugins/registry.py` | Plugin lifecycle: `PluginBase` con `on_load()`/`on_unload()`/`events`, `ToolRegistry.__init__(event_bus=None)` (DI), suscripcion automatica `on_{event}`, `load_all()`/`unload_all()` idempotentes |
| **hybrid_retriever** | `harness/memory_rag/hybrid_retriever.py` | RAG hibrido: fusion RRF (k=60) de vector denso (RuscaDB) + BM25 disperso (FTS5); DI sobre `FTSSearch` + adaptador vectorial; `HybridResult` frozen |
| **corrective_retriever** | `harness/memory_rag/corrective_retriever.py` | CRAG (arXiv:2401.15884): valida calidad de recuperacion pre-generacion; query rewrite o fallback si pobre; evaluador heuristico cero-LLM; reporta `corrective_action` (none/rewrite/fallback) |

**Ver tambien**

- [Composicion del Sistema](composicion.md) — Tecnicas frontier por agente y skill
- [Dynamic Scaling — Estrategias](dynamic-scaling.md) — Estrategias de planificacion
- [Filosofia del Sistema](../guide/filosofia.md) — Principios de diseno
