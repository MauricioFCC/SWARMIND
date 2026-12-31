# Research - Cierre de pendientes de memoria harness (ciclo 11.137)

- Fecha: 2026-12-30
- Tarea explicita: terminar los pendientes del ciclo 11.136 (maintenance
  por defecto, retiro de stores JSON legacy, bi-temporalidad de aristas,
  refs `FRONTIER_RESEARCH`, campana de mutacion y 7 skips).
- Fuentes verificadas con HTTP real (2026-12-30, HTTP 200):
  - [Zep: A Temporal Knowledge Graph Architecture for Agent Memory](https://arxiv.org/abs/2501.13956):
    validez temporal y supersession de aristas/facts.
  - [LongMemEval](https://arxiv.org/abs/2410.10813): knowledge updates y
    razonamiento temporal.
  - [Are We Ready For An Agent-Native Memory System?](https://arxiv.org/abs/2606.24775):
    maintenance localizada y update correctness.
  - [OWASP ASI06: Memory & Context Poisoning](https://genai.owasp.org/agentic-applications-2026/asi06-memory-context-poisoning):
    write gate/retrieval deny-by-default.
  - [pytest - Skipping](https://docs.pytest.org/en/stable/how-to/skipping.html):
    skips deben ser explicitos; los tests hermeticos evitan ocultar fallos.
- Evidencia local de partida (2026-12-30):
  - Copia de `$MEMORY_ROOT/data`: `store.reconcile()` sobre 15 colecciones
    (133 entradas `knowledge_catalog` + 1 `iteration_reports`) dejo
    **0 cuarentenas y 0 duplicados**; `apply_heat_policy` sobre
    `knowledge_catalog` dejo **0 evictados** (133 STM).
  - 15 refs `local://FRONTIER_RESEARCH/...` sin carpeta local: 12 en
    `evaluated/adopted` + 1 ya `unverified` + 2 en `fr0009`.
  - `persistent_memory.py`/`strategic_memory.py`: solo modulo + tests + docs
    API (0 imports en produccion).
  - 7 skips: 4 Ollama local-only, 1 chmod Windows, 2 contrato manual `atdd-spec`.

## 1. Hipotesis

- **H1 (defaults seguros medidos):** guard pass-through sin schemas, heat
  policy de recencia (sin eviccion automatica) y reconciliacion cada 500
  escrituras son seguros con la medicion local (0 cuarentenas/duplicados/
  evictados) y desactivables por env (`=0`). **Adaptacion:** activarlos por
  defecto, medir y documentar.
- **H2 (retiro legacy):** `persistent_memory.py` y `strategic_memory.py` son
  silos JSON sin uso; la SSOT es RuscaDB. **Adaptacion:** retirar modulos,
  tests y docs API; dejar nota en docs activas.
- **H3 (bietemporalidad de aristas):** el grafo debe preservar historia de
  aristas (`valid_from`/`valid_until`/`superseded_at`) y servir solo vigentes;
  actualizar una entrada del catalogo debe superseder sus aristas previas.
- **H4 (refs no verificables):** las 15 refs `FRONTIER_RESEARCH` no tienen
  archivo local; no se inventan fuentes: se marcan `unverified` en seed y se
  registra la revision en el historial temporal del catalogo.
- **H5 (mutacion y skips):** ejecutar campana de mutacion scopeada sobre los
  modulos nuevos/cambiados de memoria (Windows via runner AST; WSL/mutmut para
  evidencia), y eliminar los 7 skips con tests hermeticos (Ollama fallback a
  flota declarada, spy `os.chmod`, overlay manual en generate_skill_specs).

## 2. Resultado (despues)

- **Maintenance:** guard/heat/reconcile activos por defecto (pass-through /
  recencia sin eviccion / cada 500 writes), opt-out por env; copia central
  medida sin mutaciones destructivas.
- **Retiro:** 0 modulos/tests/API docs de `persistent_memory`/`strategic_memory`;
  docs activas actualizadas; sin imports en produccion.
- **Bietemporal:** `knowledge_graph_temporal.py` con validez/supersession;
  `query`/`neighbors`/`find_path` solo vigentes; catalogo supersede aristas al
  actualizar; persistencia JSON conserva historia.
- **Refs FRONTIER:** 14 entradas marcadas `unverified` (total 15/15) con
  revision registrada en historial; 0 refs FR en adoptado/evaluado.
- **Skips:** 7 -> **0** (3 archivos: 169 passed, 0 skipped).
- **Mutacion:** campana scopeada ejecutada (WSL Ubuntu 26.04, mutmut 3.8.1,
  `HYPOTHESIS_PROFILE=ci`, 6 modulos de memoria, 8 archivos de test, 4 workers,
  96.4 s): **1398 mutantes** (792 killed, 450 survived, 156 no_tests),
  **score evaluable 63.8 %** (792/1242) > baseline `memory_rag` 0.49. No es
  la campana completa de ~25k mutantes del paquete (deuda de meta 70 %).
- **Tests:** suite de skips objetivo 169 passed / 0 skipped; tests de memoria y
  grafo 368+ passed; gates `xtask` y suite completa en cierre.
