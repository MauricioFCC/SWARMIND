# Frontier Research - Herramientas CLI, comandos, protocolos y MCP para tokens/rendimiento

> Fecha: 2026-12-23. Ciclo frontera: integrar en SWARMIND comandos/herramientas
> que reduzcan tokens y mejoren rendimiento (CLI, comandos OpenCode, scripts,
> MCP). Alcance de implementacion: compresor de salida shell (`swarmind run`),
> CLI `swarmind map` (repomap existente) y 2 servers MCP frontera
> (`ast-grep`, `repomix`). No dependencias nuevas.

## 1. Inventario actual (Load / IDP)

| Activo | Estado |
|---|---|
| `scripts/swarmind.py` | Subcomandos: `plan`, `brief`, `evidence`, `audit`, `review`, `doctor`, `test`. `brief` ya acota spec+diff (`harness/quality/context_brief.py`). |
| `harness/quality/context_brief.py` | Brief de spec/diff con presupuesto de chars y truncado explicito; `saved_pct`. |
| `harness/context/repomap.py` | `build_repomap(root, budget_tokens, include_tests)` con ranking por menciones O(total_chars + S log S), sin CLI ni comando OpenCode. |
| `harness/memory_rag/context_compression.py` | Observation Masking/truncado para ventana de contexto; no comprime salida de comandos shell. |
| `harness/memory_rag/llm_grep.py` | grep lexical/structural/semantic budget-aware; sin wrapper de ejecucion shell. |
| `harness/tools_sandbox/mcp_servers.yaml` | 27 servers MCP (solo `fetch`, `time`, `sequentialthinking` activos por defecto); `serena`/`context7` para comprension; faltan `ast-grep` y `repomix`. |
| `.opencode/commands/` | 7 comandos (`/frontera`, `/dispatch`, `/memoria`, `/mcp`, `/patch-free`, `/re`, `/ver`); sin `/run` ni `/map`. |
| Memoria global | `knowledge_catalog.py`: repo `rtk-ai/rtk` y `modelcontextprotocol/servers` presentes; faltan docs oficiales de `ast-grep-mcp`, `repomix` y `pytest-testmon`. |

## 2. Research externo (fuentes leidas 2026-12-23)

| Fuente | Estado | Hallazgo relevante |
|---|---|---|
| RTK — https://github.com/rtk-ai/rtk | `[VERIFIED]` (README via busqueda web) | Proxy CLI (Rust) que comprime salida de comandos dev (git/pytest/ruff/...) 60-90% de tokens estimados como `bytes/4`; 3 promesas: no bloquea, nunca peor (no imprime mas que el comando), exit code passthrough; filtros por comando. |
| ast-grep MCP — https://github.com/ast-grep/ast-grep-mcp | `[VERIFIED]` (raw README leido) | Server MCP experimental stdio con busqueda estructural AST; tools verificadas: `dump_syntax_tree`, `test_match_code_rule`, `find_code`, `find_code_by_rule`; ejecucion `uvx --from git+https://github.com/ast-grep/ast-grep-mcp ast-grep-server`; seguridad workspace-relative/sin shell. |
| Repomix MCP — https://repomix.com/guide/mcp-server.md | `[VERIFIED]` (pagina leida) | `npx -y repomix --mcp`; modo `--sandbox` restringe paths y registra tools read-only: `pack_codebase`, `read_repomix_output`, `grep_repomix_output`, `file_system_read_file`, `file_system_read_directory`; incluye compresion y conteo de tokens. |
| pytest-testmon — https://pypi.org/project/pytest-testmon/ y https://www.testmon.org/ | `[VERIFIED]` (PyPI/testmon via busqueda web) | Plugin que corre solo tests afectados por cambios (coverage.py); en Python 3.14 requiere cuidado con `COVERAGE_CORE=ctrace`; primera corrida completa y riesgo de seleccionar de menos si el tracer cambia. |
| OpenCode Commands — https://opencode.ai/docs/commands/ | `[VERIFIED]` (leido en ciclo 11.124) | `.opencode/commands/*.md`, `$ARGUMENTS`, frontmatter oficial; comandos nuevos deben ser tersos y referenciar scripts existentes. |
| Research local CLI/tokens — `docs/research/frontier-2026-12-09-cli-tokens.md` | `[VERIFIED]` (archivo local) | `brief` con presupuesto explicito y `[TRUNCADO: N]`; `saved_pct`. |

### Hipotesis evaluadas

Criterios: accuracy (mide bien el ahorro/beneficio), latency (coste por uso),
scalability, robustness (falsos positivos/negativos), reproducibility
(Windows/Linux, sin red), y coste de mantenimiento.

| H | Hipotesis | Accuracy | Latency | Scalability | Robustness | Reproducibility | Decision |
|---|---|---|---|---|---|---|---|
| H1 | Compresor de salida shell interno (inspirado RTK) + CLI `swarmind run` + `/run` | Alta: mide chars/tokens antes/despues y aplica presupuesto explicito | Baja: O(chars), ~ms | Lineal | Alta: invariante `out <= raw`, exit passthrough, fallback raw | Alta: stdlib, sin binarios | **Implementar (spec shell-output-compressor)** |
| H2 | Exponer `harness.context.repomap` como `swarmind map` + `/map` | Media-alta: mapa de simbolos acotado por tokens con stats | Baja: ~100 ms repo mediano | O(files + S log S) | Media: AST parsea solo Python; omite archivos rotos | Alta: AST stdlib | **Implementar (spec repomap-cli)** |
| H3 | Agregar MCP `ast-grep` (busqueda estructural) y `repomix` (pack sandbox) al catalogo SSOT + mapeos tarea/skill | Alta: herramientas verificadas, reducen lecturas/ficheros | 0 en tests (disabled, sin red); runtime solo al habilitar | Alta | Media-alta: tools names verificados; sandbox en repomix | Alta: YAML/SSOT | **Implementar (spec mcp-frontier-servers)** |
| H4 | Integrar binario RTK externo via winget/brew/hooks | Alta en CLI real | Baja | Alta | Media: binario de terceros, plataforma, red | Baja en CI sin instalacion | **Descartar como dependencia**; se toma su diseno (invariantes) para H1 |
| H5 | Adoptar `pytest-testmon` como selector por defecto | Media: seleccion por cobertura; riesgo de falso verde si cambia tracer | Baja tras primera corrida | Alta | Media-baja en Python 3.14 (requiere `COVERAGE_CORE=ctrace`) | Media: nueva dependencia | **No ahora** (documentado; alternativa sin deps: `module_test_map`) |

### Gap analysis

| Gap medido | Evidencia | Accion |
|---|---|---|
| Salida shell sin comprimir en CLI/agentes | `scripts/swarmind.py` no tiene `run`; RTK muestra 60-90% en salidas dev | H1 `shell_compress.py` + `swarmind run` + `/run` |
| Repomap implementado pero invisible | `harness/context/repomap.py` sin CLI/comando | H2 `swarmind map` + `/map` |
| MCP sin busqueda estructural ni pack sandbox | `mcp_servers.yaml` (27 servers) sin `ast-grep`/`repomix` | H3 2 servers + catalog/tests |
| Sin comando que guie compresion de comandos | `.opencode/commands/` sin `/run` ni `/map` | comandos + contrato |
| Memoria global sin docs de estas tools | search no devuelve `ast-grep-mcp`/`repomix` | ingerir docs + feedback |
| Recursion/PBT/gates | `xtask` 20 gates; F3/F5=0 | tests nuevos <=30LC y modulos <=500LC |

## 3. Diseno medido (antes -> despues)

- **H1 `shell_compress`**: normaliza (ANSI/CRLF), minifica JSON si aplica,
  deduplica lineas, recorta lineas largas y presupuesto (head/tail con marca
  `[TRUNCADO: ...]`). Invariante `len(out) <= len(raw)`; si no, devuelve raw.
  Coste `O(N)` tiempo / `O(max_chars)` memoria. CLI: `swarmind run -- cmd...`
  exit code passthrough, resumen en stderr / `--json`.
- **H2 `swarmind map`**: reutiliza `build_repomap` (IDP); `O(T + S log S)`
  tiempo, `O(output)` memoria; JSON `{text, stats}`; salida humana con
  resumen `files/symbols/kept/tokens`.
- **H3 MCP**: 2 entradas stdio deshabilitadas (`ast-grep`, `repomix`) con
  tools verificadas; `servers_for_task`/`servers_for_skill` las cablean;
  sin red en tests (no `enabled`). Coste 0 runtime; contexto solo al habilitar.
- **Formulas**: `saved_pct = 100 * (1 - out_chars/raw_chars)`;
  `tokens_est = chars // 4`; presupuesto de lineas `head = max_lines // 2`,
  `tail = max_lines - head - 1`; mapa acotado `sum(cost(line)) <= budget_tokens`.
- **Principios**: `LBM` (la minima que cumple), `CLR` (salida legible),
  `ORT` (un comando = una capacidad), `STD` (stdlib, sin binarios externos),
  `TKN` (presupuesto explicito), `GATE` (evidencia medida).

## 5. Seguimiento 11.126 - Alternativa sin dependencias a `pytest-testmon`

Se implementa `harness/quality/test_selector.py` + `swarmind test --changed`:
reutiliza `module_test_map.build_map` (AST) para mapear `git status --porcelain`
a tests directos y por import, con fallback a targets si un `.py` de `harness/`
no mapea (evita verde silencioso). Medido en repo: cambiar
`harness/quality/shell_compress.py` selecciona 1 test; `harness/context/repomap.py`
2 tests; un modulo central como `mcp_catalog.py` mapea 441 tests (limite
documentado). Sin dependencias nuevas; `pytest-testmon` sigue evaluado y no
adoptado (tracer Python 3.14).

## 6. Seguimiento 11.127 - testmon opt-in, RTK instalado y cobertura de modulos

- `swarmind test --testmon` queda como via opt-in: detecta el plugin
  (`testmon`), devuelve exit 2 con hint si falta y fija
  `COVERAGE_CORE=ctrace` en el runner por defecto para mitigar el tracer
  `sys.monitoring` de Python 3.14; excluyente con `--changed`.
- RTK 1.4.0 instalado en el PC via `winget install rtk-ai.rtk` (verificado
  `rtk --version` y `rtk gain`); el wrapper interno `swarmind run` sigue sin
  depender del binario.
- Los 34 modulos del baseline `module_test_map` reciben tests reales y el
  baseline queda vacio; `test_adr_structure` deja de tener xfail local al
  normalizar los titulos `# ADR-` de los ADR heredados.

## 7. Seguimiento 11.128 - Mutacion memory_rag (hipotesis y evidencia)

- **Poblacion actual**: 5555 mutantes AST en 156 archivos mutables de
  `harness/memory_rag` (el censo previo de 6056 cambio con los refactors).
- **H1 (campaña completa Windows)**: ejecutar 5555 mutantes con pytest por
  mutante cuesta ~2-4 s de arranque en Windows; con 8 workers se midieron
  timeouts de 15-25 s que el runner contabiliza como `killed`, inflando el
  score. Descartada como medicion valida en esta maquina; se requiere CI/WSL.
- **H2 (alinear umbral al baseline real)**: el baseline ya ratcheteado en
  `scripts/mutation_baseline.json` es 0.49 (ronda 1: 49.08 %, 8067 muertos)
  mientras `MUTATION_THRESHOLDS` seguia en 0.48. Se alinea a 0.49.
- **H3 (tests asesinos dirigidos)**: 30 tests nuevos pinchan defaults de firma
  y ramas de `recording.py`, `knowledge_graph.py` y `semantic_cache/core.py`.
  Medicion AST scopeada con 4 workers: `knowledge_graph.py` pasa de 52/90
  (57.8 %) a **61/90 (67.8 %)**. En `recording.py` y `semantic_cache/core.py`
  la medicion quedo contaminada por timeouts bajo carga del host; no se
  reporta score de esos dos modulos.
- **No aplicado honestamente**: campaña completa y meta 70 % siguen pendientes;
  `docs/specs/tdd-mutation-gate.md` documenta el estado.
