# Harness — motor de SWARMIND

Motor Python 3.12+ (hexagonal) que el harness multi-agente usa para orquestar
agentes (OpenCode, Claude Code, Codex), gobernar memoria y ejecutar gates.
La **fuente única de verdad** es el `README.md` de la raíz y `docs/`; este
archivo es solo la referencia rápida del paquete `harness/`.

## Qué incluye

| Área | Paquete | Función |
|---|---|---|
| Orquestación | `harness/orchestrator/` | coordinator, fan-out acotado, delegación, HITL, planificador |
| Memoria | `harness/memory_rag/` | **RuscaDB** (único backend, MVCC/WAL, vectores, FTS, grafo), memoria gobernada (cuarentena, trust tiers), knowledge catalog |
| Contexto | `harness/context/`, `harness/quality/` | router de playbooks, revisión ciega, contrato de CLI, canary, contexto acotado |
| Validación | `harness/validation/` | blind review, fix evidence, PBT/mutación, gates de conclusión |
| Seguridad | `harness/security/`, `harness/guardrails/` | guardrails de contenido/tool, gobernanza, sandbox guard |
| Mejora | `harness/evolve_loop/` | Reflexion, Dream-RSI replay, destilación de fallos, skills |
| Observabilidad | `harness/observability/` | latencia p50/p95/p99, HARNESS.json (harness card), telemetría |

## Requisitos

- **Python 3.12+** y `uv` (o pip).
- **RuscaDB** (motor nativo): la DLL se instala con `python scripts/install.py`
  o se compila con `cargo build -p ruscadb-ffi` (ver README raíz).
- Los gates se ejecutan con `python scripts/xtask.py check` (20 gates).

## Estructura (resumen)

```text
harness/
├── orchestrator/      # agentes, fan-out, scheduler, HITL
├── memory_rag/        # RuscaDB store, retrieval híbrido, catálogo
├── quality/           # review_rules, feature_map, playbooks, canary, brief
├── validation/        # blind_review, mutation/pbt, dual_verify
├── observability/     # latencia, harness_card, telemetría
├── evolve_loop/       # reflection, dream replay, skill generator
└── tests/             # ~8.8k tests (pytest)
```

## Comandos frecuentes

```bash
python scripts/swarmind.py plan "<tarea>"        # playbook + pasos
python scripts/swarmind.py brief --spec S --diff D
python scripts/swarmind.py doctor                # salud en un comando
python scripts/swarmind.py map "<consulta>"      # mapa de simbolos acotado
python scripts/swarmind.py run -- <cmd>         # salida comprimida
python scripts/swarmind.py test --changed       # solo tests afectados
python scripts/swarmind.py test harness/tests/test_x.py
python scripts/xtask.py check --skip tests      # 20 gates estaticos
python scripts/publish.py                       # push + sync global
```

## Memoria

RuscaDB es el único backend persistente local-first. El motor vectorial legacy
se retiró del runtime; `scripts/migrate_lance_to_rusca.py` solo existe como
herramienta de importación del formato antiguo.

## Documentación

- `README.md` (raíz): visión general y quickstart.
- `docs/README.md`: hub bilingüe de documentación (Diátaxis).
- `docs/specs/`: contratos funcionales con ACs testeables.
- `docs/research/`: investigación frontera por ciclo.
- `docs/src/es/`: documentación en español (roadmap, arquitectura, guías).
