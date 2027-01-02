# AGENTS.md — Doctrina de trabajo para agentes en SWARMIND

> **Session-start hook** (patrón superpowers): este archivo se inyecta al inicio
> de cada sesión de agente para que la metodología esté siempre activa.

## ¿Qué es SWARMIND?

Harness Python de orquestación multi-agente (opencode, Claude Code, Codex)
con: orchestrator con fan-out paralelo + votación gobernada, model routing
small/frontier con fallback, memoria central portable (RuscaDB por defecto;
backend vectorial alternativo opcional), token economics, validación PBT/mutation real, y
aceleración GPU CUDA.

## Reglas universales (siempre activas)

```
RSF: Research First | investigar ANTES de ejecutar
IDP: Idempotencia | si ya esta implementado NO reimplementar
ERR: Errores legibles | WHAT+WHY+WHERE | sin except silencioso
ARQ: hexagonal + DI | KISS | DRY | type hints | pathlib
SEG: 0 secrets | validate input | mask logs | parametriza SQL
DOC: docstrings ES OBLIGATORIAS | 0 funciones sin docstring
TST: core >=80% | pre-commit gates | 0 except silenciosos
CPL: Compila al final | escribe codigo+tests completos y compila una vez al cerrar la unidad de trabajo | prohibido compilar por paso
CMT: conventional commit type(scope): descripcion
TKN: Cache-Shape | Structured Compact | Failure-Spend
AGR: Guardrails | layers | type hints | tamano | imports prohibidos
UPG: Upgrade Continuo | ultimas versiones estables | investigar antes
FRS: Frontier Research | web research SIEMPRE antes de resolver
VER: Verificacion autonoma | SIEMPRE ejecuta el check y muestra evidencia
```

## Principios de simplicidad (SMP, siempre activos)

> Destilados de `RuscaDB/docs/research/frontier-2026-11-30-write-path-2.md`
> (research de SPEC-0211/0212: prepared, HNSW por lotes, Arrow, spill JSONL).
> Aplican a cualquier feature del harness, no solo al motor.

```
SMP1 : opcion mas simple que cumple el AC | H1 antes que H2/H3 | complejidad extra exige medicion
SMP2 : una unidad por lote | 1 reserva + 1 build de indice + 1 transaccion + 1 commit | nunca fsync por fila
SMP3 : no cambiar la asintota sin medir | O(n log n) con menos constantes antes que paralelismo | benchmark o nada
SMP4 : validar antes de mutar | dimensiones/esquema/tipos primero | cero filas parciales
SMP5 : atomicidad por defecto | lote = transaccion con rollback completo | prohibido "insertar y reparar"
SMP6 : memoria acotada por diseno | streaming O(chunk) | nunca cargar el archivo entero
SMP7 : equivalencia con el camino simple | lote == inserciones individuales | test de equivalencia obligatorio
SMP8 : estado con un solo dueno | handle/sesion explicita | un modulo stateless no inventa sesion
SMP9 : una convencion por borde | reutilizar formato/API existente | no crear un segundo protocolo
SMP10: lo no viable se documenta | WASM prepared, AST completo, Arrow Flight | "no aplicado" con motivo
```

## Alcance de esta sesión: SWARMIND-only

Esta sesión trabaja **solo** sobre SWARMIND. Los demás proyectos del DEV-SPACE
(RuscaDB, core-quant-engine, Misellium, Historia Clínica...) son **solo
lectura**: se pueden leer, citar y consultar, pero no se modifican desde aquí.

- Código, tests, docs, commits y `python scripts/publish.py` → solo en SWARMIND.
- Si otro proyecto necesita una mejora, el entregable es una **spec** (y el
  research si aplica) escrita en la carpeta de ese proyecto (`specs/`,
  `docs/research/`). Ahí termina esta sesión: no se implementa en ese repo.
- Prohibido desde aquí: editar código ajeno, commitear o pushear en otro repo,
  ni revertir cambios de otra sesión. Los commits de otros repos los decide su
  dueño.
- Los gates (`scripts/xtask.py`, pytest, ruff...) y la propagación global
  (`publish.py`) aplican solo a SWARMIND.

## Verificación autónoma obligatoria (VER)

Doctrina frontier 2026 (Anthropic, "Building Effective Agents"): **un agente
nunca afirma, verifica**. Al completar cualquier cambio:

1. **Da al agente un check que pueda ejecutar**: tests, build, lint, o exit
   code — no pedir "revísalo", pedir "ejecuta `pytest` y muéstrame el output".
2. **Exige evidencia, no afirmación**: cita el output real del check (pass
   rate, exit code, líneas de error) en la respuesta final.
3. **Itera hasta pasar**: si el check falla, corrige y re-ejecuta; no entregar
   con check rojo ni parchear el test para "pintar verde" (anti-patrón).
4. **Checks de skills**: tras editar `.opencode/skills/*`, ejecuta
   `python scripts/validate_skills.py --strict` y muestra el resultado.
5. **Checks de código**: tras tocar `harness/`, ejecuta los tests del módulo
   afectado (p. ej. `pytest harness/tests/test_<modulo>.py -q`) + ruff.

## Compilación diferida (CPL — obligatoria en lenguajes compilados)

Durante la fase de escritura NO se compila por archivo ni por paso: se
escriben el código y los tests en su totalidad y se compila **una sola vez**
al cerrar la unidad de trabajo (tarea/crate/PR). Al compilar, comando
acotado: `cargo check -p <crate>` → `cargo clippy -p <crate> -- -D warnings`
→ `cargo test -p <crate>`; nunca `build` ni `--all-features` de rutina.

Por qué: cada compilación intermedia es un round-trip agéntico; en Rust el
coste de compilación domina y los errores del compilador al final son una
cola de trabajo, no un desastre (evidencia: migración Bun 2026,
`docs/research/frontier-2026-12-22-compile-last-agents.md`).

Excepciones:

- Fase de corrección: un error a la vez, `cargo check` tras cada fix;
  prohibido corregir en lote y recompilar una sola vez.
- Lotes masivos/migraciones: escribir todo sin compilar, luego check por
  crate con gates automatizables (escalera de fases).
- Python y lenguajes interpretados: no compilan; el análogo es correr
  tests/lint al final de la unidad (ya lo exigen TST/VER).

## Revisión ciega antes de pedir revisión (política)

Un agente **no** pide revisión con la conversación del autor: quien revisa con
todo el contexto hereda los mismos puntos ciegos (EGM). El paquete se genera
con gates deterministas y solo entonces se envía:

```bash
git diff | python scripts/blind_review.py --spec docs/specs/<feature>.md --git-diff
```

- **Exit 0** = paquete aprobado; **exit 1** = bloqueado (secretos, rutas
  personales, diff truncado o alcance excesivo). Un paquete bloqueado no se
  revisa: primero se limpia el diff.
- El autor no aprueba su propio diff (maker-checker / Binnacle).
- Los checks deterministas van antes que cualquier juez de modelo.
- El fan-out de subagentes se justifica por tarea: un equipo de agentes puede
  consumir ~7× los tokens de una sesión; el coste se paga con resultado.

## Ciclo Frontera (petición explícita)

Si el usuario pide «carga skills/agentes + **<tarea>**, research SOTA,
`O(n²)→O(n)`, spec/SDD, TDD adversarial, docs», ejecuta el ciclo completo. Atajo:
`/frontera <tarea>`. Procedimiento canónico (SSOT):
`.opencode/skills/frontier-engineering/SKILL.md`.

| Fase | Gate |
|---|---|
| **Load** | manifest de skills/agentes/specs/memoria + IDP (auditar antes de reimplementar) |
| **Research** | `docs/research/frontier-<fecha>-<tema>.md`; ≥3 hipótesis, URLs o `[UNVERIFIED]`, gap analysis |
| **Design** | trade-offs, fórmulas y complejidad `O(·)` antes→después |
| **Spec** | `docs/specs/` con ACs testeables; solo si `Δquality > 0 ∧ Δcost < 0` |
| **TDD** | oráculo congelado, rojo→verde, PBT + mutantes; gates: ruff, vulture, arquitectura+ratchet, complejidad, ruff-ratchet, preview, pep649, skills |
| **Docs** | CHANGELOG + roadmap + MEJORAS + ADR; commit en español y `python scripts/publish.py` |

Cierre obligatorio: evidencia real (pytest, exit codes) y declaración honesta de
lo no aplicado y por qué.


## Catálogo de conocimiento (MEM — obligatorio)

La memoria primaria de conocimiento técnico vive en `Memory_Proyects/data/`
(colección RuscaDB `knowledge_catalog` + grafo). **Se consulta antes de
investigar y se alimenta después de usar**; sin feedback envejece y pierde
efectividad.

1. **Consultar**: `python scripts/knowledge_catalog.py search "<tema>"` (o
   `KnowledgeCatalog.context_block(query)` desde código).
2. **Usar**: aplica la entrada y anota su `catalog_id`.
3. **Registrar**: `python scripts/knowledge_catalog.py feedback "<tema>" --ids <ids> --outcome useful|stale|missing --note "..."`.
4. **Alimentar**: si `missing`, añade la fuente al seed local
   (`Memory_Proyects/data/knowledge/local_sources.seed.json`); si es pública,
   al seed del repo; reingiere.
5. **Actualizar**: si `stale`, corrige la entrada (nuevo contenido = nueva
   versión) y reingiere.
6. **Comentar**: documenta en la nota qué se aplicó o qué faltó; revisa
   `... gaps` para cerrar la cola.

Regla: una consulta sin feedback es conocimiento perdido. Spec:
`docs/specs/knowledge-catalog.md`.

## Modo tutor (aprendizaje opt-in)

Cuando el usuario pide **entender o aprender** (no entregar), activa el modo
tutor en vez de resolver:

1. `python scripts/tutor.py start "<tema>" --mode guide`.
2. Una pregunta por turno; exige un intento antes de la pista.
3. Escalera P0 pregunta → P1 concepto → P2 pista local → P3 parcial; la
   solución **solo** con `tutor solve --confirm`.
4. Registra `tutor attempt`/`tutor hint`; cierra con autoexplicación y
   `tutor review` (1/7/16/35 días).
5. **No** lo actives en tareas de implementación/entrega: ahí manda la
   ejecución normal.

Evidencia: Harvard 2025 (>2× vs clase activa), Wharton/PNAS 2025 (+48%
práctica pero -17% examen al delegar), Anthropic 2026 (delegación <40% vs
65-86% preguntando). Skill: `socratic-tutor`.

## Cómo trabajar aquí

1. **Investigar antes de ejecutar** (RSF/FRS): lee el código existente, revisa
   `git log`, verifica que no esté implementado (IDP).
2. **Skills**: los skills viven en `.opencode/skills/` (50 skills, formato spec
   Agent Skills de la Linux Foundation). Cada skill tiene `SKILL.md` +
   `SKILL.min.md` + frontmatter (name/domain/description/version/
   project_agnostic). Valida con `python scripts/validate_skills.py --strict`.
   Propagación: `python scripts/publish.py` sincroniza **solo** el global
   (`~/.config/opencode`); los proyectos ya no guardan copias del cerebro.
3. **ADRs**: las decisiones de arquitectura se documentan en
   `docs/src/es/adr/` (internos, NO se pushean al remoto).
4. **Docs oficiales**: README.md (inglés, público), docs/src/es/ (español,
   primario), CHANGELOG.md, docs/.MEJORAS_SWARMIND.md. Los ADR NO se mencionan
   en la documentación pública.
5. **Tests**: pytest en `harness/tests/` (~8.8k passing, 0 failed; suite local 8896 passed en 11.137). TDD siempre-on.
   Ruff 0 errores, vulture 0 dead code, deuda AGR 0.
6. **Commits**: conventional commit en español (`feat(scope): mensaje`).
7. **Push**: los ADR (docs/src/es/adr/) se versionan localmente pero NO se
   pushean (`.githooks/pre-push` lo bloquea — permite solo borrados).
8. **Entrega por feature** (`FIC`/`DOM`/`HIT`/`OWN`/`DEC`): una feature se
   trabaja con ficha en `docs/fdd/`, mapa de dominio vivo y dueño de archivo;
   *integrado* solo lo marca una persona. Un bug puntual no necesita ficha
   completa, pero tampoco se sale de la constitución (`FRC`).

## Referencias rápidas

- Roadmap: `docs/src/es/roadmap/estado.md`
- Mejoras log: `docs/.MEJORAS_SWARMIND.md`
- Agentes: `.opencode/agents/` (26 agentes, `mode` declarado; flota del
  coordinator sincronizada por contrato en `test_opencode_runtime_contract.py`)
- Registry de skills: `.opencode/skills/skills_registry.yaml`
- Capa de entrega FDD: `docs/fdd/` (dominio, ficha, estado)
- Principios completos: `.opencode/core/base_principles.md`
