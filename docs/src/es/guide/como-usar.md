# Como Usar Swarmind

Swarmind es un sistema multi-agente que recibe tareas en **lenguaje natural** y las ejecuta con calidad automatica. No necesitas preambulos ni mencionar estandares — todo esta embebido.

## 1. Delegacion Directa con `@`

Usa `@` seguido del nombre del agente para delegar explicitamente:

```bash
python harness/run.py "@builder: implementa una API REST en Rust con endpoints /users CRUD"
```

El sistema enruta directamente al agente indicado. Si la tarea requiere multiples disciplinas, el `coordinator` hara **fan-out** automatico a los otros agentes.

| Agente | Ejemplo |
|--------|---------|
| `@builder` | `@builder: crea un modulo de autenticacion JWT en Python` |
| `@scientist` | `@scientist: investiga arquitecturas event-sourcing vs CQRS` |
| `@guardian` | `@guardian: audita seguridad del codigo en src/auth` |
| `@evolve` | `@evolve: optimiza el skill de trading para reducir latencia` |
| `@coordinator` | `@coordinator: organiza el proyecto completo con pipeline CI/CD` |

### Ejemplos completos

**Construir una API:**

```bash
python harness/run.py "@builder: implementa API REST en Rust con GET/POST /items,
usa Axum, PostgreSQL, y documentacion OpenAPI. Aplica todos los estandares."
```

Builder escribe el codigo, Scientist investiga la mejor arquitectura, Guardian genera tests.

**Auditar seguridad:**

```bash
python harness/run.py "@guardian: audita src/api/ --threat-model STRIDE --owasp-top10"
```

Guardian ejecuta SAST, modela amenazas, y Builder corrige hallazgos automaticamente.

**Proyecto completo de trading:**

```bash
python harness/run.py "@coordinator: disena e implementa un sistema de market making
con CQE Rust, backtesting, y dashboard en tiempo real"
```

Coordinator descompone en DAG, Scientist investiga estrategias, Builder implementa, Guardian testea.

## 2. Sin `@` — Deteccion Automatica de Agente

Si omites `@`, el **DifficultyRouter** analiza el mensaje y asigna automaticamente al agente mas adecuado segun las palabras clave detectadas:

| Mensaje | Agente asignado |
|---------|----------------|
| "implementa una funcion de ordenamiento en Go" | builder |
| "investiga papers sobre transformers 2026" | scientist |
| "audita la seguridad del sistema" | guardian |
| "mejora el rendimiento general del sistema" | evolve |
| "organiza el sprint de la semana" | coordinator |

El sistema aplica **Swiss Watch**: todos los agentes relevantes arrancan simultaneamente y el coordinator consolida al final.

## 3. Comandos del Sistema

### Comandos personalizados OpenCode (`.opencode/commands/`)

Se invocan con `/` en la TUI de OpenCode y reciben la tarea con `$ARGUMENTS`:

| Comando | Descripcion |
|---------|-------------|
| `/frontera <tarea>` | Ciclo frontera adaptativo por stack/lenguaje y docs del proyecto: load -> research -> design -> spec -> TDD -> docs |
| `/dispatch <tarea>` | Plan de agente, skills, MCP y check VER (`scripts/plan.py`) |
| `/memoria <consulta>` | Busca en el catalogo global, registra feedback y revisa gaps |
| `/map <consulta>` | Mapa de simbolos del repo acotado por tokens (`swarmind map`) |
| `/run <comando>` | Ejecuta un comando y comprime su salida (`swarmind run`) |
| `/mcp <tarea>` | Catalogo de servers MCP recomendados (SSOT `mcp_servers.yaml`) |
| `/ver <cambio>` | Verificacion obligatoria con evidencia real |
| `/re <objetivo>` | Ingenieria inversa con evidencia (triaje, brief, hipotesis, handoff) |
| `/patch-free <instruccion>` | Micro-edicion con `beam-patcher` |

`/frontera` detecta primero el stack y las convenciones reales del proyecto
(`AGENTS.md`, README/docs, CI y manifiestos) y adapta los gates: Python usa
pytest/ruff/mypy, Rust `cargo fmt/clippy/test`, JS/TS sus scripts de
lint/test/typecheck, Go `gofmt/vet/test`, docs-only valida docs sin forzar
TDD de código. La matriz completa vive en
`.opencode/skills/frontier-engineering/reference/project-adaptation.md`.
Mantiene la esencia: investigación con fuentes, documentación real del
proyecto, spec/ADR según convención y principios universales (RSF/FRS, IDP,
VER, honestidad).

Tambien disponibles en la fachada CLI: `swarmind run -- <cmd>` (comprime la
salida antes de leerla) y `swarmind map --budget N` (RepoMap acotado).
Comandos nativos utiles de la consola OpenCode: `@archivo` adjunta contexto,
`!comando` ejecuta shell en la sesion, `/` lista comandos; `/new`, `/sessions`,
`/models`, `/agents`, `/undo`, `/redo`, `/editor`, `/btw`.

### Comandos `!` del harness (`python harness/run.py "!..."`)

| Comando | Descripcion |
|---------|-------------|
| `!health` | Estado del sistema: agentes activos, skills cargados, sesion actual |
| `!metrics` | Metricas de rendimiento: tokens consumidos, latencia, hits de cache |
| `!skill list` | Lista todos los skills disponibles (50 skills) |
| `!session` | Muestra el estado de la sesion actual y subtareas pendientes |
| `!reset` | Reinicia el contexto de la sesion actual |
| `!help` | Muestra esta guia rapida de comandos |
| `!db capabilities` | Qué expone la DLL de RuscaDB y qué símbolos faltan |
| `!db health` | Integridad, LSN, cache de consultas, búsqueda binaria y grafo |
| `!db stats` | Colecciones y métricas del store RuscaDB activo |
| `!db backup <ruta>` | Backup online del motor |
| `!db gc` | Recolecta blobs no referenciados |
| `!db reconcile` | Reconcilia colecciones con el motor |
| `!rag ingest` / `!rag search` / `!rag stats` | Ingesta, búsqueda híbrida y estado del RAG |

Ejemplo:

```bash
python harness/run.py "!health"
```

Retorna: agentes activos, skills cargados por agente, y estado del orquestador.

## 4. Flujo de Trabajo Tipico

1. **Escribe tu tarea** en lenguaje natural, con o sin `@agente`
2. **Coordinator analiza** la complejidad (DifficultyRouter) y descompone en DAG de subtareas (TaskPlanner)
3. **Los agentes ejecutan** en paralelo segun dependencias del DAG
4. **Worktable debate** (si aplica): 13 expertos discuten calidad y trade-offs
5. **Consolidacion**: coordinator unifica resultados y presenta el output final

## 5. Modo Iterativo

Swarmind preserva contexto entre interacciones. Puedes refinar:

```bash
python harness/run.py "@builder: anade un endpoint DELETE a la API anterior"
```

El sistema recupera el contexto de la sesion y opera sobre el codigo existente sin partir de cero.
