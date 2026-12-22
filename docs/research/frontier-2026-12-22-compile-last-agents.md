# Frontier research — política «compilar solo al final» para AGENTS.md en Rust y otros lenguajes

- **Fecha:** 2026-12-22
- **Tarea explícita:** agregar a AGENTS.md (global + repos Rust + repo de
  ejemplo) la política de escribir tests y código **en su totalidad** y
  compilar **solo al final**, tras investigar cómo optimizar la configuración
  de AGENTS.md para Rust y otros lenguajes.
- **Autor:** sesión OpenCode (GLM-5.3-Flash), ciclo frontier-engineering.

## 1. Contexto y alcance

La política propuesta se inserta en la doctrina del harness (AGENTS.md global,
SSOT en `SWARMIND/AGENTS.md`, propagado a `~/.config/opencode/AGENTS.md` por
`sync_opencode_global.py`). Los repos con doctrina propia reciben una sección
específica; los repos con stub `<!-- SWARMIND:generated -->` heredan del global
sin edición (SSOT + presupuesto de contexto).

## 2. Fuentes (leídas o verificadas)

| # | URL | Qué aporta | Estado |
|---|---|---|---|
| 1 | https://book.longcipher.com/en/blog/bun-zig-to-rust/ | Evidencia de producción: migración Zig→Rust de Bun (535.496 líneas, 11 días, 64 agentes): Fase A «el código no necesita compilar», `cargo check` una sola vez al inicio de la fase B, errores como cola de trabajo; «las peticiones de compilación frecuentes por agente son un asesino de rendimiento»; lista prohibida incluye «no ejecutar comandos lentos (cargo build, suites grandes)» | Leída completa |
| 2 | https://www.skills.sh/impertio-studio/rust-claude-skill-package/rust-agents-compile-fix | Regla de la **fase de corrección**: «ALWAYS use cargo check (not cargo build) while iterating… ALWAYS recompile after each fix. NEVER batch-fix many errors and recompile once» | Leída completa |
| 3 | https://doc.rust-lang.org/cargo/commands/cargo-check.html | `cargo check` omite la generación de código final; más rápido que `build`; algunos diagnósticos solo aparecen en codegen | Leída (resumen oficial citado en búsqueda) |
| 4 | https://agricidaniel.github.io/rustacean/patterns/Use-cargo-check-While-Editing | Recomendación humana: check frecuente «antes de que los errores se acumulen en un lote confuso»; limitación: check no prueba link/tests | Leída (resumen) |
| 5 | https://codex.danielvaughan.com/2026/03/31/codex-cli-rust-teams/ | «La compilación es lenta… el agente disparará builds completos caros cuando bastarían comandos acotados»; `-p <crate>` para no expandir la matriz | Leída (resumen) |
| 6 | https://www.agentlint.app/templates/rust/ | «No ejecutes `cargo test --workspace` tras cada micro-edit; usa `cargo test -p <crate> <test>`» | Leída (resumen) |
| 7 | https://oleg.is/blog/agents-md-agent-readable-repos | AGENTS.md corto e imperativo; instrucciones negativas solo cuando bloquean un fallo observado; «los archivos cortos se siguen mejor»; verificar qué carga realmente cada herramienta | Leída (resumen) |
| 8 | https://agentreadme.com/guides/rust | Los comandos primero, convenciones después; mínimo viable: install + verify | Leída (resumen) |
| 9 | https://nixxel.co.th/en/articles/rust-vs-go-agentic-ai/ | Pipeline mínimo antes del handoff: fmt → check → clippy → test; el coste se desplaza de «escribir» a «verificar» | Leída (resumen) |
| 10 | https://andrewkelley.me/post/my-thoughts-bun-rust-rewrite.html | Contrapunto: la disciplina de review no se puede saltar; la velocidad de compilación del compilador Zig (90 ms incremental) | Cita indirecta [UNVERIFIED] |

## 3. Hipótesis evaluadas

Criterios: latencia (round-trips), robustez (ruido de errores), escalabilidad
(workspaces grandes), reproducibilidad (gates declarados), costo (tokens/pared).

### H1 — Check frecuente (compilar en cada paso)

- Pro: errores acotados al cambio actual; recomendación estándar para
  **humanos** editando (fuente 4).
- Contra: en un bucle agéntico cada `cargo check` es un round-trip de
  herramienta + re-serialización de contexto; con N pasos cuesta
  `N·(T_check + T_rt)`; en workspaces grandes T_check domina.
- Veredicto: óptimo para edición humana; subóptimo como política de agente.

### H2 — Lote completo sin compilar (Bun Phase A→B)

- Pro: máxima velocidad de escritura; los errores del compilador se convierten
  en cola de trabajo paralelizable (16.000 errores / 64 agentes / horas,
  fuente 1); «compilación frecuente por agente mata el servidor».
- Contra: en cambios pequeños produce un lote de errores ruidoso; exige
  disciplina de review (contra Kelley, fuente 10).
- Veredicto: óptimo para lotes masivos y migraciones.

### H3 — Híbrido por unidad de trabajo (elegido)

- Escritura: código + tests de la unidad completa **sin compilar**.
- Cierre de la unidad: **una sola** pasada de verificación
  (check acotado `-p <crate>` → clippy → test acotado).
- Corrección: iterar **un error a la vez** con `cargo check` (fuente 2).
- Pro: reduce las compilaciones de `O(N)` a `O(U)` (U = unidades de trabajo,
  U ≪ N) sin perder la ortogonalidad del fix-loop.
- Contra: requiere definir «unidad de trabajo» con claridad en la política.

## 4. Modelo de costo (design previo)

```
Coste_compilar_cada_paso  = Σᵢ (T_check(i) + T_rt)
Coste_lote_al_final       = T_check(final) + Σₑ (T_fix(e) + T_check(fix))

T_rt      : round-trip agéntico (invocación de tool + contexto), domina con N grande
T_check   : decrece con la compilación incremental, pero nunca es 0
N_errores : acotado por la disciplina de escritura (tips/clippy limpios)
```

Reducción de complejidad de round-trips: `O(N)` → `O(U + N_errores)`.

## 5. Gap analysis

- Nadie publica una política AGENTS.md que separe fase de **escritura**
  (batch) de fase de **corrección** (1-error-a-la-vez): Bun lo hizo en su
  workflow, no como política de repo; skills.sh cubre solo la corrección.
- Las plantillas AGENTS.md para Rust (agentlint, codex-rs, agentreadme)
  recomiendan comandos acotados pero no la disciplina de diferir el compilo.
- Para lenguajes interpretados (Python/JS) el análogo correcto es «escribir
  todo y correr tests/lint al final de la unidad»: ya es el patrón de los
  gates del harness (TST/VER), no requiere nueva política por repo.
- Catálogo de conocimiento MEM (`scripts/knowledge_catalog.py`): **falló** con
  error en `KnowledgeGraph.__init__` (hallazgo honesto; sin feedback
  registrado esta sesión).

## 6. Decisión

Adoptar H3 como política canónica (con H2 como variante explícita para lotes
masivos), redactada conforme a fuentes 7-8: corta, imperativa, con el motivo
al lado, sin prosa genérica.
