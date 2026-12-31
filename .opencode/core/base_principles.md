---
description: Principios universales v4.3.0 - N1+N2 siempre, N3 bajo demanda + capa de entrega FDD/DDD (ficha, mapa de dominio, hitos, propiedad de archivos, decisiones cerradas, friccion proporcional; ADR-0106) + FND Foundation-First (entorno antes que producto) + taxonomia de adherencia biyectiva (IFEval/DRFR) + RPA re-anclaje post-compaction (N2) + CPD fundamentos de competicion (ADR-0070) + TDD adversarial/mutante/PBT/pairwise/BVA/metamorphic/fuzz (ADR-0077) + DORA/ShapeUp/trunk/RFC/postmortem (ADR-0083) + ADV verificacion adversarial atacante/steelman/juez + SWE-ABS/RvB + convenciones de codigo Clean Architecture/validacion de input/fail-fast tipado/AAA/atomicos (ADR-0098)
inherit:
  - core/base_principles.md
  - core/fde_principles.md
name: base-principles
project_agnostic: true
version: 4.3.0
---

# PRINCIPIOS UNIVERSALES | Multi-nivel

Fuente unica de verdad para todos los skills, gates y agentes.
N1+N2 siempre inyectados; N3 bajo demanda (ver seccion final).

---

## NIVEL 1 -- ESENCIAL (siempre inyectado; reglas atomicas CHECK)

```md
RSF: Research First | estado del arte ANTES de ejecutar | no resolver de memoria
IDP: Idempotencia | si ya existe NO reimplementar | solo mejorar con delta demostrable
ERR: Errores legibles | WHAT+WHY+WHERE | sin except silencioso
ARQ: hexagonal + DI | KISS + DRY + YAGNI | type hints | pathlib
SEG: 0 secrets | mask logs | SQL parametrizada | sin eval/exec
DOC: docstrings ES (Args/Returns/Raises) | 0 funciones sin docstring | docs 1:1 en API
TST: core >=80% | TDD adversarial + mutantes + PBT + pairwise | coverage es piso | 0 except silenciosos
CMT: conventional commit type(scope): descripcion | <=72 chars
FDE: bridge product<->reality | delta = gap a cerrar | mission > persona
EVO: learn->design->experiment->analyze | cognition persiste | loop se repite
POC: proceso > herramienta | sin harness = silo | 5 preguntas antes de adoptar
TKN: Cache-Shape | Structured Compact | Failure-Spend | Observation Masking
PBT: property-based | invariantes + templates | -59% alucinaciones
CEN: Context Engineering | relevancia primero | chunking + progressive disclosure
BTR: Behavioral Tracing | decision + rationale + confidence | fingerprints por agente
AGR: guardrails de arquitectura | layers | tamano | imports prohibidos
SVE: SemVer MAJOR.MINOR.PATCH | changelog | skills y prompts versionados
UPG: Upgrade Continuo | ultima version estable | investigar antes | migrar si conviene
NAM: snake_case archivos+vars+funcs | PascalCase clases | UPPER_SNAKE constantes | nombres que se explican solos
TYP: type hints publicas | PEP 604 X|Y | TypeVar/aliases | sin Any innecesario | mypy --strict
IMM: frozen dataclasses | NamedTuple | tuple sobre list | copy sobre mutar
SOL: SRP+OCP+LSP+ISP+DIP | una responsabilidad | depender de abstracciones
MAG: sin literales magicos | constantes con nombre | Enum para discretos
FSZ: max 30 lineas | una responsabilidad | guard clauses | complejidad <10
CMP: composicion sobre herencia | HAS-A sobre IS-A | jerarquias <=2
DEM: solo amigos directos | sin chains a.b.c.d | tell dont ask
EDV: evidencia medible, no preferencia | benchmark -> decidir -> heredar en SSOT -> iterar
FRS: Frontier Research | web research SIEMPRE | solucion mas avanzada/eficiente/confiable | docs + commit al final
RSV: Roadmap Sync | cada >=5 refactors leer roadmap + retrospectiva | features de frontera
FND: Foundation-First | entorno antes que producto | walking skeleton + CI <90s + seguridad antes
SPE: Spec-First | spec ANTES de ejecutar | outcome + exit criteria | sin spec = sin start
DOM: Mapa de dominio | docs/fdd/dominio.md vivo | entidades + lenguaje ubicuo | DDD si el dominio es complejo
FIC: Ficha por feature | accion + resultado + objeto | corte vertical + criterios demostrables | estado para retomar
FRC: Friccion proporcional | elegir -DD por requisito | irreversible = spec + ADR + rollback | puntual = fix + test
OWN: Propiedad de archivos | un solo coordinador por ola | cada archivo con dueno | paralelo sin archivos compartidos
GATE: Evidence-Gated | claim->evidence->gate | 0 false-DONE | T1 determinista + T2 judge + T3 regresion
HIT: Hitos FDD | disenado->implementado->verificado->integrado | integrado SOLO lo marca una persona | sin evidencia = no hecho
DEC: Decisiones cerradas | tema/decision/por que | invariantes con una sola puerta | el doc manda
FAIL: Failure Registry | fallos en JSONL | destilar en skills | aprender del error
SBX: Sandboxing | aislamiento por tarea | rollback plan | timeout/contenedor como minimo
CPD: Competicion | edges+invariants+O(·) medido ANTES de codear | diagnose->repair->regenerate | doble verificacion
ADV: Verificacion adversarial | atacante->steelman->juez | T siempre ultimo | fortalecer antes de confiar
CLA: Clean Architecture | Presentation->Application->Domain<-Infrastructure | dominio puro | ports/adapters + DIP
CLR: claridad > astucia | optimiza para el lector | se lee mas de lo que se escribe
ORT: ortogonalidad | una pieza = una responsabilidad | interfaces pequenas
STD: stdlib y tecnologia aburrida primero | cada dependencia se justifica | copiar > depender
VAL: Input Validation | todo input externo validado contra schema ANTES del dominio | Pydantic/Zod
FST: Fail-Fast tipado | error tipado con cause + contexto | nunca swallow
AAA: Test AAA | Arrange-Act-Assert | 1 test = 1 criterio | mocks en unit
ATM: Atomic Changes | 1 commit/PR = 1 preocupacion logica
AUT: automatiza lo mecanico | formato/lint/migraciones deterministas | no se debate
LBM: Less can be more | la minima que cumple
```

---

## TAXONOMIA DE ADHERENCIA (v4.2.0)

Cada codigo N1 pertenece a UNA categoria y un modo de cumplimiento. Los
CHECK son instrucciones verificables binarias (IFEval/DRFR: 1 regla = 1
criterio atomico); los GUIDE son orientativos (se citan por ID, nunca se
parafrasean â€” Ribeiro: el compliance es pattern matching fragil).

La tabla es **biyectiva con el N1** (52 codigos): ningun codigo N1 queda sin
categoria y ningun codigo de la tabla falta del N1. `tests/test_principles_fdd.py`
lo verifica; `DOR`, `OPS` y `QLT` son N2 y no entran aqui.

| Cat | Nombre | Codigos | Modo |
|-----|--------|---------|------|
| PRC | Proceso e investigacion | RSF, IDP, FRS, EDV, RSV, FND, SPE, UPG, POC, ATM, AUT | CHECK |
| ARC | Arquitectura y codigo | ARQ, SOL, CMP, DEM, NAM, TYP, IMM, MAG, FSZ, AGR, CLA, CLR, ORT, STD, LBM | CHECK |
| QLT | Calidad y testing | TST, PBT, GATE, CPD, ADV, AAA | CHECK |
| SEC | Seguridad y aislamiento | SEG, SBX, VAL | CHECK |
| DOC | Documentacion y commits | DOC, CMT, SVE | CHECK |
| CTX | Contexto y tokens | CEN, TKN | CHECK |
| GOV | Gobernanza y evidencia | ERR, FAIL, BTR, EVO, FDE, FST, HIT, DEC | CHECK |
| FDD | Entrega por feature y dominio | DOM, FIC, FRC, OWN | CHECK |

Reglas de uso (DRFR + SID + FollowBench):

1. **Una regla = un criterio atomico.** Si una linea tiene "X y Y", dividir.
2. **Citar por ID**: `CPD` o `ADR-0070:CPD`, nunca reescribir la regla.
3. **Densidad > detalle**: mas palabras por regla NO mejora adherencia
   (AAAI 2408.08781, 4 niveles probados).
4. **Self-restatement**: cada 10 respuestas restatear rol + 3 reglas mas
   criticas (IDs suficientes).
5. __Re-anclaje post-compaction (RPA)__: tras CADA compactacion recargar
   este N1 + agente activo + skills (bloque `<<RE-ANCHOR>>` via
   `harness/memory_rag/reanchor.py`). El summary retiene ~17% de las
   restricciones; el bloque las restaura (>90%).
6. **Jerarquia de conflicto**: formato > proceso > estilo (Wei: CoT verboso
   vs output conciso â€” resolver con orden explicito).

Fundamentos de competicion modernos (CPD, arXiv 2506.22954 + Wonda ICML 2026):

- **Checklist ANTES de codear**: edges + invariants + BigO + constraints I/O.
   El 44% de los fallos de LLMs en competicion es design (28.6%) + boundary
   (15.5%) â€” prevenibles con checklist.
- **Repair en 3 fases**: P1 diagnosticar contra taxonomia (design/boundary/
   condition/type/IO) â†’ P2 reparar anclado a la categoria â†’ P3 regenerar con
   info aumentada (5/80 â†’ 46/80 AC con este framework).
- **Invariants con verificacion real**: citar invariante + comprobarla
   (Best-of-N filtering); invariante invalida se descarta, no se repara.
- **Dual verification**: solucion vs brute-force de referencia para
   confirmar complejidad sin OJ externo.

---

## NIVEL 2 -- ESTANDAR (inyectado si budget >70%; incluye la matriz -DD)

| Cat | Reglas |
|-----|--------|
| __RSF__ | Research First: investigar estado del arte ANTES de ejecutar. Buscar papers/frameworks actuales. Elegir lo mas avanzado. Esto hace el sistema atemporal. |
| __IDP__ | Idempotencia: si la funcionalidad ya existe, NO reimplementar. Solo mejorar si hay delta demostrable. Verificar con `git log`, `cognition store`, ADRs existentes. Si ya esta implementado y funciona, pasar a la siguiente tarea. |
| __ARQ__ | Hexagonal ports/adapters + DI. __KISS__ (Keep It Simple): preferir la solucion obvia. __DRY__ (Don't Repeat Yourself): extraer logica repetida a utils. __YAGNI__ (You Aren't Gonna Need It): no anadir configuracion para futuros casos hipoteticos. Type hints publicas. Pathlib siempre. |
| __SEG__ | Secrets 0 hardcode: `os.getenv()`. Logs mask PII/data. Input sanitize. SQL parametrizada. No `eval()/exec()`. `sys.path.insert(1,)` nunca `insert(0,)`. Bandit + pip-audit en CI. |
| __DOC__ | Docstrings ES: Args/Returns/Raises (NumPy style). README/CHANGELOG ES. Codigo EN. Docs 1:1 en API/interfaz changes. `Griffe` para autodoc moderno (reemplaza legacy sphinx.ext.autodoc). Validar docs AI-generated con `pytest-examples` o doctest. |
| __TST__ | pytest framework. Core coverage >=80% (line+branch `--cov-branch`; 100% line con 60% branch = tests decorativos). New feature = new test + integration. Pre-commit gates. 0 `except Exception: pass` sin logger. __Adversarial TDD__ (AdverTest arXiv:2602.08146): loop test-vs-mutante co-evolutivo (M genera mutantes context-aware que hackean blind-spots de T; T los mata; +8.56% fault-detection, +63% vs EvoSuite); supervivientes = senal (no repetir mutantes en zonas ya cubiertas). __SWE-ABS__ (arXiv:2603.00520): asumir inflacion (1/5 "resuelto" es incorrecto); two-stage: slicing a regiones no testeadas + patches plausibles-pero-incorrectos como adversarios (rechaza 19.71%; top 78.80%â†’62.20%). __RvB loop__ (redâ†’reporteâ†’patchâ†’verificacion): iterar hasta que el exploit no reproduce (`verified_fixed`). __Mutation testing__ con `mutmut`/`cosmic-ray`: MS>=70% merge, objetivo >=85% nightly; suite manual dirigida donde mutmut da falsos negativos (imports de paquete). __Pairwise t=2__ (70-98% fallos son 1-2-way, NIST): covering array sobre variables discretizadas; subir a t=4-6 si hay supervivientes (fallos son <=6-way; 36626->1818, -95%). __BVA por variable__: min-1/min/min+1/max-1/max/max+1/0/""/None/NaN/overflow (~15% fallos boundary, 7x densidad). __Snapshot__ con `syrupy` para outputs grandes. |
| __OPS__ | Timeout >=30s I/O. Retry 3x exponential backoff + jitter. Circuit breaker. __OpenTelemetry__ para tracing distribuido (OTLP exporter). Log JSON estructurado con `trace_id`, `span_id`, `request_id` (structlog). Fallback plan. Health checks: liveness vs readiness. __Prometheus metrics__ para SLO. WAL obligatorio antes de tool-calls costosos. __Trunk-based__ (DORA elite): integrate-daily (ninguna rama vive >1 dia), squash merge, merge != release (dark ship con `FeatureFlags`, `SWARMIND_FF_*=1`); CI T1 (<90s) como green-trunk gate. |
| __DOR__ | __DORA como SLO (elite: deploy on-demand, lead <1h, CFR <5%, MTTR <1h)__: medir deploy frequency, lead time commitâ†’verde, change failure rate (TST + mutation MSâ‰¥70%, no solo coverage) y time-to-restore (rollback plan SBX por fan-out). Solo 19% de equipos son elite (DORA 2024); el tier low crece 17%â†’25%: sin platform team se cae al low. |
| __CMT__ | Conventional commit `type(scope): msg #ISSUE`. <=72 chars. Pre-commit hook: secrets+size+lint+test. __Conventional Comments__ para comentarios de PR. __Signed commits__ (GPG/SSH) en ramas main. |
| __QLT__ | __DEPRECATED v2.4.0__: cubierto por NAM, TYP, IMM, SOL, MAG, FSZ. Mantener solo como referencia historica. Codigo listo/sin hardcode. Conciso: 1 responsabilidad por funcion. Sin constantes magicas (siempre con nombre). |
| __ERR__ | Errores accionables: WHAT (que fallo) + WHY (causa) + WHERE (linea/archivo/funcion). Sin except silencioso. Logger siempre con contexto. Stack trace estructurado. __Sentry__ o similar para captura centralizada. __Error budgets__ (SRE). |
| __TKN__ | Cache-Shape Discipline (-38% tokens), Structured Compaction (-41% costo), Scoped Context (-44% tiempo), Failure-Spend Governance, Observation Masking, Phase-Scheduled MAS (-27.3% tokens). Effective-Input-Price = inp * miss_ratio * price + out * price. __2026__: usar modelos small para tareas simples (router por complejidad), cache de tool results, batching de invocaciones, prompt caching (Anthropic/OpenAI), speculative decoding para inferencia. |
| __WFP__ | __Workflow Patterns__: 4 patrones de flujo reutilizables: Evaluator-Optimizer (generaâ†’evaluaâ†’loop), Voting (N variantesâ†’rankingâ†’mejor), Critique-Revise (generaâ†’criticaâ†’revisa), Parallel-Transform (fan-outâ†’transformaâ†’fan-in merge). Retry cost -51%. __2026__: aÃ±adir MapReduce para tareas grandes (dividir â†’ paralelo â†’ reducir). __R1 reasoning__ (DeepSeek destilado): reasonâ†’verifyâ†’reflectâ†’final con `verdict` explÃ­cito y longitud controlada (early-stop al verificar; anti-hedging). |
| __RPA__ | __Re-Pin After compaction__ (antes N1; v4.0.0 lo mueve a N2): tras CADA compactacion recargar N1 + rol + skills + agentes (`<<RE-ANCHOR>>` via `harness/memory_rag/reanchor.py`). El summary retiene ~17% de las restricciones; el bloque restaura >90%. 65% de los fallos post-compaction son drift. |
| __PBT__ | Property-Based Testing con templates de holes rellenables. 7 templates predefinidos (sorting, idempotent, pure, boundary, roundtrip, commutative, associative). Reduce alucinaciones -59%, costo -3.8x. __2026__: `hypothesis` 6.x con `@given` + `assume()`, profiles, health checks, deadlines. __Adversarial refinement__ (PROBE ACL'26): Validator genera contra-implementaciones que pasan la propiedad debil -> Generator la endurece (+9.79pp MS, 95% vs 65% correctness). __Metamorphic__ como PBT sin oraculo: MR reversibles (`reverse(reverse(x))==x`, `encode(decode(x))==x`, `f(x+k)==f(x)+k`). __Fuzzing dirigido__: parsers/fronteras (JSON/URLs/regex) con oraculo no-crash+roundtrip+timeout. |
| __CEN__ | Context Engineering: Least-Recent Context First (relevancia al inicio), Structured Chunking (metadatos por bloque), Progressive Disclosure (instruccionâ†’ejemplosâ†’datos). __2026__: usar `cache_control` breakpoints en prompts LLM, incluir timestamps en facts, versioning de system prompts. |
| __BTR__ | Behavioral Tracing: cada decision registra action+chosen+rationale+confidence. Fingerprint de comportamiento por agente. Reportes de consistencia y auditoria. __2026__: OpenTelemetry spans + GenAI semantic conventions (`gen_ai.*` attrs). Langfuse/LangSmith para observability de agentes. |
| __AGR__ | Architectural Guardrails: type hints obligatorios, max 60 lineas/funcion, prohibido except:pass, imports prohibidos (eval, exec, pickle). Validacion automatica post-generacion. __2026__: ruff reglas `A` (builtins shadowing), `C4` (comprehensions), `PIE` (misc), `RET` (returns), `SIM` (simplify), `TID` (tidy imports), `ARG` (unused args), `ERA` (commented-out code). Pre-commit enforcement. |
| __SVE__ | Semantic Versioning MAJOR.MINOR.PATCH para skills y agent prompts. CHANGELOG automatico. Trazabilidad de regresiones por scaffolding. __2026__: usar `release-please` o `commitizen` para automatizar versionado. Conventional commits + automerge en CI. |
| __FDE__ | Bridge productâ†”reality. Delta = gap a cerrar. Mission > persona. Glue 50% integracion. Speed-to-value primero. Diplomacia tecnica. Zero-trust. |
| __EVO__ | Loop learnâ†’designâ†’experimentâ†’analyze. Cognition store persiste lecciones. Experiment DB registra todo. Best snapshot automatico. SURS >= 90% en cada deploy. |
| __POC__ | Proceso sobre herramienta: toda tool/modelo/agente nuevo se adopta como proceso orquestado (fan-out + votaciÃ³n gateâ‰¥70, memoria SSOT, orÃ¡culos PBT/mutation, KPIs) o se descarta. 5 preguntas: problema, responsable, datos, mediciÃ³n, escalado. Caso ORCA 2026. |
| __MCL__ | MetaClaw continual meta-learning: skill-driven fast adaptation + RL process reward optimization. Skills como behavioral instructions que evolucionan. MARS reflection single-cycle. |
| __MKS__ | Memento-Skills: skill-as-memory en cognition store. Router contrastivo recupera lecciones relevantes. ERL heuristics > raw trajectories para transferencia entre skills. |
| __UPG__ | __Upgrade Continuo (regla universal)__: TODO stack tecnologico debe estar en la ultima version estable viable. Investigar ANTES de actuar (web research exhaustiva + mesa de trabajo). Lenguajes, librerias, frameworks, runtimes, dependencias build, deps transitivas: TODAS. Si una version mas reciente es incompatible con el codigo actual, se documenta el delta y se migra. Si existe alternativa mas eficiente (mismo problema, menor costo/memoria/latencia), se evalua via mesa de trabajo y se migra. Excluye: paquetes en EOL (deprecation > 6 meses) sin LTS, alphas/betas/RCs inestable, versiones que rompen contratos publicos sin migracion posible. |
| __NAM__ | __Naming Convention (Clean Code)__: codigo en INGLES con semantic naming. Archivos Python: `snake_case.py` (modulos), `PascalCase/` (paquetes). Funciones y variables: `snake_case`. Clases: `PascalCase` (sustantivos, NO verbos). Constantes: `UPPER_SNAKE_CASE`. Booleanos: prefijo `is_`, `has_`, `can_`, `should_`. Funciones: verbo + accion (`get_`, `set_`, `compute_`, `validate_`, `parse_`, `is_`). Archivos de test: `test_<modulo>.py` refleja el archivo fuente. Sin magic numbers (usar constantes con nombre). Sin single letters (excepto `i`, `j`, `k` para loops, `e` para exceptions, `T` para TypeVar). Sin Hungarian notation. Sin abreviaciones no-standard. Si el nombre necesita comentario para entenderse, el nombre esta mal. |
| __TYP__ | __Type Hints (PEP 484/604)__: TODA interfaz publica debe tener type hints. Usar `X \| Y` (PEP 604, Python 3.10+) en lugar de `Union[X, Y]`. `list[int]`, `dict[str, Any]` no `List`, `Dict` (Python 3.9+). TypeVar para generics. `type X = ...` para type aliases. `NewType` para tipos distinctos. Evitar `Any` (usar `object` o generics). mypy --strict en CI. Type hints en dataclasses, NamedTuple, signatures. Return type `-> None` explicito si no retorna. |
| __IMM__ | __Inmutabilidad por defecto__: preferir estructuras inmutables para reducir bugs y habilitar reasoning concurrente. `frozen=True` en dataclasses. `NamedTuple` para records inmutables. `tuple` sobre `list` cuando no se muta. `MappingProxyType` para views de dicts. `frozenset` para sets inmutables. NO mutar parametros de entrada (copiar si es necesario). `dataclasses.replace()` para "mutar" inmutables. Inmutabilidad permite hashables, cache, reasoning funcional, y elimina bugs de aliasing. |
| __SOL__ | __SOLID Principles__: (1) __SRP__ Single Responsibility: cada clase/funcion hace UNA cosa. (2) __OCP__ Open-Closed: abierto a extension, cerrado a modificacion (usar protocolos, ABC, dependency injection). (3) __LSP__ Liskov Substitution: subtipos sustituibles por tipos base sin romper comportamiento. (4) __ISP__ Interface Segregation: interfaces pequenas y especificas (no "fat interfaces"). (5) __DIP__ Dependency Inversion: depender de abstracciones (Protocol, ABC), no de concreciones. Inyectar dependencias via __init__. |
| __MAG__ | __Magic Numbers / Constantes__: NUNCA literales magicos en codigo. Si un valor tiene significado de negocio, nombrarlo. `MAX_RETRIES = 3`, `DEFAULT_TIMEOUT = 30.0`, `RETRY_BACKOFF = 0.5`. Tablas de lookup (`COLOR_MAP = {...}`) en lugar de if-elif-else chains. `Enum` para valores discretos (`class Status(Enum): ACTIVE = "active"; DELETED = "deleted"`). Constantes a nivel de modulo (no dentro de funciones). Excepciones: 0, 1, -1, "" (literales obvios), numeros matematicos pi=3.14 (usar `math.pi`). |
| __FSZ__ | __Function Size__: funciones MAX 30 lineas (excluyendo docstring; Google style guide sugiere 40 como limite laxo, preferimos 30). Si excede: extraer helpers, aplicar guard clauses tempranas, dividir por responsabilidad. Una funcion = una tarea. Si el nombre necesita "and" o "or", dividir. Parametros: max 4-5 (si mas, usar un dataclass de input). Cyclomatic complexity < 10. Return temprano sobre if-else anidados. |
| __CMP__ | __Composition over Inheritance__ (GoF 1994): preferir COMPOSICION (HAS-A: "tiene un") sobre HERENCIA (IS-A: "es un"). Usar protocolos/ABC pequenos inyectados como componentes. Evitar jerarquias de herencia >2 niveles. Strategy pattern, State pattern, Decorator pattern son composicion. Herencia solo para tipos claramente relacionados (ej. Exception -> ValueError). Mixing composicion+herencia: subclase para especializar, composicion para variar comportamiento. |
| __DEM__ | __Law of Demeter__ (Principle of Least Knowledge, 1987): un objeto solo habla con sus "amigos directos" (sus propios metodos, sus atributos, los metodos de los objetos que recibe como parametro, los objetos que crea). NO chains: `customer.wallet.money.total()` (3 puntos = 2 violaciones). Max 1 punto por linea: `total = customer.total_money()` (delegar). Favorece Tell-Dont-Ask: en vez de pedirle datos a un objeto y decidir por el, pedirle que el mismo decida (command/query separation). Reduce acoplamiento y facilita testing. |
| __FRS__ | __Frontier Research & Solution (regla universal obligatoria)__: TODO requerimiento del usuario â€” sea cual sea â€” debe iniciar con __busqueda web exhaustiva__ para identificar la solucion MAS avanzada (frontera), de mejor calidad, mas eficiente y mas confiable disponible en el momento. NO resolver desde memoria o habitos: investigar primero. Criterios de eleccion: (1) frontier 2026 (papers, frameworks, tools), (2) calidad (adoptada, mantenida, documentada), (3) eficiencia (menor costo/memoria/latencia), (4) confiabilidad (estable, testada, comunidad). AL FINALIZAR toda tarea: __actualizar documentacion__ (README/CHANGELOG/ADRs si aplica) y __crear commit__ (conventional commit). |
| __FND__ | __Foundation-First (entorno antes que producto)__: en un proyecto nuevo el PRIMER artefacto NO es una feature. Orden F0: (1) scaffolding reproducible (repo desde template, `.editorconfig`/`.gitignore`/`LICENSE`/`SECURITY.md`, lockfile, devcontainer); (2) `AGENTS.md` CORTO (~100 lineas = mapa, no manual) + constitution/principios machine-readable; (3) gates locales T1 (formatter+linter+type-checker+pre-commit) con **CI <90s** (Google: feedback casi instantaneo por check-in; DORA: CI+trunk son elite); (4) seguridad EN el scaffold (secret scanning+push protection, SAST, SBOM, branch protection, `#![forbid(unsafe_code)]`/`deny.toml`/`cargo-geiger` en Rust, `bandit`/`pip-audit` en Python); (5) ADR-0001 + ADRs de las <=3 decisiones irreversibles (Nygard) + fitness functions (Ford/Parsons/Kua); (6) **Walking Skeleton** (Cockburn) / **Tracer Bullet** (Pragmatic): slice vertical end-to-end con tests que SE CONSERVA, no prototipo; (7) **Thinnest Viable Platform**/golden path (Team Topologies; en 2026 el consumidor tambien es un agente); (8) identidad el dia 1 SOLO si publicas (org/dominio/registry; PEP 752 prefix). Fuentes: NIST SSDF SP 800-218/218A, SLSA, DORA 2025 (la IA AMPLIFICA el entorno â€” uno malo tambien), GitHub Spec Kit/Amazon Kiro (constitutionâ†’specifyâ†’planâ†’tasks), AGENTS.md (>60k repos), OpenAI harness engineering. |
| __SPE__ | __Spec-First (Proof-or-Stop, Huang 2026) + SDD (Spec-Driven Development)__: TODO output de agente es un CLAIM, no estado. Lifecycle transitions solo avanzan cuando evidencia fresca satisface un gate predicate. Plantilla `specs/<task>.md` obligatoria ANTES de ejecutar: outcome medible, FR/NF, exit criteria, sandbox scope, rollback plan. Sin spec = sin start. Reduced false-DONE de 31/1800 a 2/1800 en ablation. __SDD__: ciclo Specâ†’Testâ†’Code del skill atdd-spec (contratos SDD con pre/postcondiciones + failing_test en `harness/context/skill_contract.py`, ADR-0048); el spec define el contrato, el test failing lo fija, el codigo lo satisface â€” nunca codigo sin contrato. __Shape Up__: el spec es un pitch con `appetite` (tiempo fijo, scope variable) + `boundaries`; fan-out vota en betting table (gate â‰¥70%), lo que pierde va a cooldown (cognition + deuda AGR), no a backlog. __RFC vs ADR__: RFC si >1 dependencia/riesgo o cambia contrato publico (propuesta debatible pre-trabajo); ADR solo post-decision; cambio pequeno â†’ PR directo con spec minima. |
| __GATE__ | __Evidence-Gated Lifecycle (Pondero CI-for-Agents 2026)__: 3-tier gates: __T1__ deterministic (<90s, blocks merge): schema validation, lint, test, security scan. __T2__ LLM-judge (<10min, blocks merge): behavioral spec, rubric scoring, majority voting repeat:3, judge temp=0. __T3__ regression (<60min, alert-only): nightly full suite, cross-model comparison. Spec y evals cambian juntos (SVE). Cost-arithmetic para judge models. |
| __FAIL__ | __Failure Registry (Socratic-SWE, Qu 2026)__: Cada fallo se registra en `harness/db/failures.jsonl` con: failure_type, error_msg, root_cause, resolution, skill_derived, severity. Evolve loop lee el registry â†’ distilla en skills â†’ genera tareas dirigidas que address capability gaps. Skills deduplicated por similaridad semÃ¡ntica. Solver-gradient alignment reward para task quality. +7.80 SWE-bench despuÃ©s de 3 iteraciones. __Postmortem blameless__ (SEVâ‰¥2, plantilla `specs/postmortem_template.md`): timeline + 5 whys (si culpa a persona, seguir preguntando) + action items con dueÃ±o+fecha; sin culpa, el sistema fallo. |
| __SBX__ | __Sandboxing (Docker Sandboxes + Cloudflare Dynamic Workers 2026)__: Aislamiento de fallos: cada fan-out task puede correr en entorno aislado. Docker microVM para coding agents (Claude Code, Codex, OpenCode) con `--dangerously-skip-permissions`. Cloudflare V8 isolates: 100x mÃ¡s rÃ¡pido que containers (ms startup, MB memory). Python-native: Pyodide/WASM para tool execution. Governance layer: network policies, filesystem controls. Rollback plan obligatorio antes de ejecutar. |
| __CLA__ | Clean Architecture (ADR-0098): direccion de dependencias `Presentation->Application->Domain<-Infrastructure`. El dominio es puro (0 imports de frameworks/DB); la infraestructura implementa los ports del dominio via DIP. Complementa ARQ (hexagonal). |
| __VAL__ | Input Validation (ADR-0098): TODO input externo (HTTP/CLI) se valida contra un schema ANTES de tocar el dominio (Zod/Pydantic). Complementa SEG (validate input). |
| __FST__ | Fail-Fast tipado (ADR-0098): errores tipados con `cause` + contexto; nunca swallow ni mensaje generico (`raise ... from error` en Python). Complementa ERR (WHAT+WHY+WHERE). |
| __AAA__ | Test AAA (ADR-0098): Arrange-Act-Assert, 1 test = 1 criterio; mocks en unit (0 DB/red real). Complementa TST. |
| __ATM__ | Atomic Changes (ADR-0098): 1 commit/PR = 1 preocupacion logica. Complementa CMT. |

### METRICAS Y FORMULAS UNIVERSALES (EDV/CPD/TST/SEG/TKN/FDE/LBM)

- **O(·) (CPD/EDV):** cota asintotica superior: `f(n)=O(g(n))` si existen
  `c>0, n0` tales que `0 <= f(n) <= c·g(n)` para todo `n >= n0`. Declarar
  antes de codear y medir `R(N)=T(2N)/T(N)` (~2 lineal, ~2.2 `n log n`, ~4
  cuadratico) con el gate N/2N/4N; no es adorno ni aplica a tareas no
  algoritmicas.
- **Master theorem / amortizado (CPD):** `T(n)=aT(n/b)+f(n)` -> Theta segun
  el caso; secuencias con coste amortizado O(1) via potencial; elegir la
  estructura por coste total, no por un microbenchmark aislado.
- **Coste/valor (EDV/FDE/LBM):** `ROI=(B-C)/C`; Pareto: `Δquality>0 ∧
  Δcost<0`; `E=P(error)·C(error)+C(proceso)`; precio efectivo de tokens
  `EIP=in·miss_ratio·p_in+out·p_out` (TKN).
- **Paralelismo/colas (CPD/TKN/FDE):** Amdahl `S(N)=1/((1-p)+p/N)` techo
  `1/(1-p)`; Little `L=lambda·W` para WIP/tiempo de ciclo. Paralelizar solo
  si `p` justifica el coste.
- **Calidad (TST/PBT/GATE):** `coverage=hit/total`; `MS=killed/(total-equiv)`;
  deteccion `1-(1-p)^n`; Beta posterior `(alpha+s)/(alpha+beta+s+f)`. Reportar
  denominador/varianza; MS>=70%, coverage>=80% como pisos.
- **Seguridad/fiabilidad (SEG/VAL/ADV):** Riesgo `P×I`; `ALE=ARO×SLE`;
  serie `R_sys=prod(R_i)`; paralelo `R_sys=1-prod(1-R_i)`. Fallar cerrado;
  redundancia solo donde el riesgo la justifica.
- **Complejidad/entropia (FSZ/CLR/CEN):** McCabe `M=E-N+2P` (FSZ <10);
  Shannon `H=-sum p·log2(p)` bits (limite de compresion; CEN/TKN).
- **Uso:** toda formula declara supuestos/unidades; sin medicion es estimacion
  `[UNVERIFIED]`; `harness/quality/principle_metrics.py` implementa los
  calculadores puros y valida dominios.

### FDD — entrega por feature y dominio (ADR-0106)

La capa de entrega no reemplaza el N1: lo operacionaliza. Una feature es un
corte vertical con nombre de resultado; la ficha es el estado que otra sesion
puede retomar sin el chat. Plantillas en `docs/fdd/`.

- **DOM**: `docs/fdd/dominio.md` es el mapa vivo (entidades, agregados,
  lenguaje ubicuo, donde vive cada una). Se actualiza con la feature, no en un
  relevamiento aparte. DDD aplica cuando las reglas del dominio son complejas.
- **FIC**: una ficha por feature (`docs/fdd/ficha-template.md`). Nombre =
  accion + resultado + objeto. Incluye objetivo, alcance, criterios con su
  demostracion, dominio/arquitectura, archivos y duenos, decisiones, evidencia
  y proximo paso. No copia codigo: apunta a el.
- **HIT**: hitos `disenado -> implementado -> verificado -> integrado`.
  *Integrado* lo marca una persona, nunca el agente. Un turno, un test aislado
  o un merge no mueven un hito solos. Afirmar sin evidencia = no hecho.
- **FRC**: la friccion crece con el costo de equivocarse. Cambio puntual =
  fix + test de regresion; feature = ficha; cambio irreversible o de contrato
  = spec + ADR + rollback + decision cerrada.
- **OWN**: cada archivo tiene un dueno en la ficha; un solo coordinador escribe
  por ola. Los frentes en paralelo no comparten archivos; si comparten, se
  serializan.
- **DEC**: tabla tema/decision/por que. Los invariantes tienen una sola puerta
  (el doc manda antes que el codigo); reabrir una decision exige evidencia
  nueva y una persona.

### Matriz de seleccion «-DD» (FRC)

| Requisito | Enfoque | Artefacto | Gate |
|---|---|---|---|
| Feature de usuario con valor | FDD | ficha con nombre de resultado y corte vertical | criterios demostrables + HIT |
| Dominio con reglas complejas | DDD | `docs/fdd/dominio.md` (entidades, agregados, lenguaje ubicuo) | revision del mapa + DOM |
| API publica o contrato entre servicios | CDD/SDD | OpenAPI/AsyncAPI + spec del cambio | contrato versionado + SPE/SVE |
| Cambio de comportamiento | TDD/ATDD | test rojo con criterio de aceptacion | TST + GATE |
| Comportamiento de negocio acordado | BDD | escenario condicion->accion->resultado | criterio aceptado por la persona |
| Migracion irreversible o de datos | SDD | spec + ADR + rollback | SPE + SBX + DEC |
| Libreria, SDK o CLI publica | RDD | README de uso antes del codigo | ejemplo ejecutable |
| Bug puntual | Fix + regresion | test que reproduce + fix | TST (sin ficha completa) |
| Cambio visual | Maqueta + BDD | recorrido con estados + escenario | aprobacion humana |
| Infraestructura interna | FDD (ola 0) | ficha/tarea con criterio observable | GATE |

Se elige el artefacto que minimiza el costo esperado
`E = P(error)·C(error) + C(proceso)`, no el que mas guste al agente.

---

## NIVEL 3 (bajo demanda)

> N3 completo (referencia detallada) movido a `.opencode/core/base_principles_full.md`
> (Progressive Disclosure / Scoped Context: N1+N2 siempre, N3 solo cuando se necesita).
> Contiene: checklists ARQ, SEG, DOC, TST, OPS, ERR, CMT, QLT, FDE, EVO, UPG, TYP,
> IMM, SOL, MAG, FSZ, NAM, CMP, DEM, FRS, FDD (ficha/dominio/hitos/duenos) + MAPA
> DE ROLES->CATEGORIAS + ABREVIACIONES.
> Cargar SOLO si el agente necesita detalles de implementacion, tabla de roles o abreviaciones.
> Sesiones locales 9B (ctx 16K): inyectar `.opencode/core/base_principles.min.md`
> (solo N1) en vez de este archivo.

### FND - Foundation-First (Fase F0: entorno antes que producto)

Aplica al INICIO de un proyecto nuevo (greenfield) o al adoptar un modulo
grande. El primer commit NO es una feature: es el entorno + spec + test RED.
Cita: `FND` o `ADR-XXXX:FND`. Fuente de la doctrina: `specs/foundation-first.md`.

- [ ] **Scaffolding reproducible**: repo desde template; `.editorconfig`,
      `.gitignore`, `LICENSE`, `README.md`, `SECURITY.md`, `CHANGELOG.md`;
      lockfile congelado; `.devcontainer.json` (o entorno hermetic).
- [ ] **Contrato para agentes**: `AGENTS.md` CORTO (~100 lineas = mapa, no
      manual) + `constitution.md`/principios machine-readable del proyecto.
      (OpenAI: ~1M LOC desde repo vacio con scaffold+AGENTS.md escritos por agente.)
- [ ] **Gates T1 locales primero**: formatter + linter + type-checker +
      pre-commit; **CI <90s** como green-trunk gate (Google: feedback casi
      instantaneo por check-in; DORA: CI+trunk son capacidades elite).
- [ ] **Seguridad en el andamiaje** (no despues): secret scanning + push
      protection, SAST/code scanning, SBOM, dependabot; branch protection con
      status checks; `#![forbid(unsafe_code)]`/`deny.toml`/`cargo-geiger`
      (Rust), `bandit`/`pip-audit` (Python). (NIST SSDF 800-218/218A, SLSA, OpenSSF Scorecard.)
- [ ] **ADR-first**: ADR-0001 "registrar decisiones" + ADRs de las <=3
      decisiones irreversibles (lenguaje, persistencia, transporte, formato).
      (Nygard ADR; Ford/Parsons/Kua fitness functions.)
- [ ] **Fitness functions**: cada caracteristica arquitectonica clave tiene una
      funcion objetiva automatizable que la protege (no una intencion).
- [ ] **Thinnest Viable Platform / golden path**: el camino feliz (crear,
      testear, desplegar) documentado en wiki/script; NO construir un portal.
      (Team Topologies; en 2026 el consumidor tambien es un agente.)
- [ ] **Walking Skeleton / Tracer Bullet**: slice vertical end-to-end con tests
      (se CONSERVA y evoluciona, no es prototipo). (Cockburn; Pragmatic Programmer.)
- [ ] **Spec machine-readable ANTES de features**: `specs/<feature>.md`
      (outcome, FR/NF, exit criteria, sandbox, rollback) + primer test en RED
      (SPE + GATE). Sin spec = sin start.
- [ ] **Identidad el dia 1 SOLO si vas a publicar**: org en GitHub, dominio,
      reserva de nombre en registries (crates.io/PyPI/npm; PEP 752 prefix).
      Si es privado/renombrable: ruido, no bloquea el arranque.
- [ ] **Verificar**: `git log` del primer commit = scaffold+spec+test; CI T1
      verde; 0 secrets; ADR-0001 presente.
- [ ] **Skills que aplican**: architect, devops, builder, guardian, product-manager.

### UPG - Upgrade Continuo (regla universal para TODO stack)

- [ ] **Aplicar a TODO cambio de stack** (no solo upgrades completos):
   - [ ] Lenguajes: Python, Rust, TypeScript, Go, etc. â€” ultima estable
   - [ ] Librerias/frameworks: Django, FastAPI, React, numpy, torch â€” ultima estable
   - [ ] Runtimes: uv, npm, cargo, pip â€” ultima estable
   - [ ] Build deps: setuptools, hatchling, maturin â€” ultima estable
   - [ ] Deps transitivas (incluidas via lockfile) â€” todas en latest

- [ ] **Protocolo obligatorio antes de cambiar versiones**:
   1. **Investigacion web exhaustiva** (PyPI, GitHub releases, endoflife.date, blogs oficiales)
   2. **Mesa de trabajo** con la siguiente estructura minima:
      - Inventario actual vs. ultima estable (tabla con todas las deps)
      - Analisis de incompatibilidades (breaking changes, EOL, deprecation)
      - Alternativas mas eficientes evaluadas (e.g., `lancedb` vs `duckdb-vss`)
      - **Consenso**: voto unanime, mayoria cualificada, o decision justificada del coordinator

   3. **Implementacion incremental**: lockfile regenerado, tests, lint, scanner
   4. **Validacion**: suite de tests + bandit + scanner + cross-platform (Win/Linux)
   5. __Propagacion local__ (sync opencode + deploy_all) â€” NUNCA push automatico
   6. **PR al usuario** con mesa de trabajo adjunta para revision y aprobacion

- [ ] **Criterios de exclusion** (no upgrade automatico):
   - Paquete en EOL con deprecation > 6 meses y sin LTS
   - Alpha/beta/RC inestable en produccion
   - Breaking change sin ruta de migracion posible (deferred a ADR)
   - Incompatibilidad con hardware/OS objetivo (e.g., Python 3.13 en Win7)

- [ ] **Metricas de exito**:
   - Cobertura de tests no disminuye
   - Latencia P95 no aumenta > 10%
   - 0 vulnerabilidades nuevas de severidad HIGH/CRITICAL
   - Lockfile sin duplicados (un solo version por paquete)

- [ ] **Frecuencia sugerida**: investigacion trimestral + upgrade inmediato cuando hay EOL < 6 meses
- [ ] **Skills que aplican esta regla por defecto**: builder, scientist, guardian, evolve

### TYP - Type Hints (PEP 484/604/585)

- [ ] **TODAS las funciones publicas** deben tener type hints en signature + return type
- [ ] **PEP 604** (`X \| Y`) preferido sobre `Union[X, Y]` (Python 3.10+)
- [ ] **PEP 585** (`list[int]`, `dict[str, Any]`) preferido sobre `List`, `Dict` (Python 3.9+)
- [ ] **TypeVar** para generics: `T = TypeVar("T")`
- [ ] **Type aliases** con `type X = ...` o `TypeAlias`
- [ ] **NewType** para tipos distinctos: `UserId = NewType("UserId", int)`
- [ ] **Evitar `Any`** â€” preferir `object`, generics, o `Unknown`
- [ ] **mypy --strict** en CI (zero errors policy)
- [ ] **Return type** explicito:
   - `-> None` si no retorna
   - `-> T` o `-> T \| None` segun contrato

- [ ] **Dataclasses y NamedTuple**: tipos explicitos en fields
- [ ] __Funciones complejas__: `from __future__ import annotations` para PEP 604 en Python <3.10
- [ ] **Protocols** para interfaces estructurales: `class Renderable(Protocol): def render(self) -> str: ...`
- [ ] **Generics**: `class Repository(Generic[T]): def get(self, id: str) -> T | None: ...`
- [ ] **Validacion en CI**:
   - `mypy harness/ --strict --ignore-missing-imports`
   - `pyright harness/` como segunda opinion
   - 0 disallow_untyped_defs, 0 disallow_incomplete_defs

- [ ] **Ejemplos**:
   - `X def get(id): return db.query(id)` -> `OK def get(self, id: str) -> User | None: return self._db.query(id)`
   - `X items = []` -> `OK items: list[Item] = []`
   - `X def calc(x, y): return x + y` -> `OK def add(self, x: float, y: float) -> float: return x + y`

### IMM - Inmutabilidad por defecto

- [ ] **`frozen=True` en TODAS las dataclasses** que no muten
- [ ] **`NamedTuple` para records inmutables** simples (3-5 campos, sin metodos)
- [ ] **`tuple` en lugar de `list`** cuando la coleccion no se muta
- [ ] **`frozenset` para sets inmutables**
- [ ] **`MappingProxyType`** para views read-only de dicts
- [ ] **NO mutar parametros de entrada** (copiar si se necesita modificar)
- [ ] **`dataclasses.replace()`** para "mutar" inmutables (crea nueva instancia)
- [ ] **Inmutabilidad permite**:
   - Hashable (usable en set/dict keys)
   - Cache (hash estable)
   - Reasoning funcional (sin side effects)
   - Thread-safety (sin locks)
   - Eliminacion de bugs de aliasing

- [ ] **Excepciones justificadas** (mutabilidad necesaria):
   - Buffers de I/O (numpy arrays, file handles)
   - Builders/fluent APIs
   - State machines (donde mutar es el proposito)

- [ ] **Ejemplos**:
   - `X @dataclass class User: name: str` -> `OK @dataclass(frozen=True) class User: name: str`
   - `X result = (); result += (1,)` -> `OK result: tuple[int, ...] = (1,)`
   - `X def update(d, k, v): d[k] = v` -> `OK def with_value(d, k, v) -> dict: return {**d, k: v}`

### SOL - SOLID Principles

- [ ] **SRP** (Single Responsibility): cada clase/funcion hace UNA sola cosa
   - `X class UserManager: def create(): ...; def send_email(): ...; def generate_report(): ...` (3 razones para cambiar)
   - `OK class UserManager: ...; class EmailService: ...; class ReportGenerator: ...`

- [ ] **OCP** (Open-Closed): abierto a extension, cerrado a modificacion
   - Usar Protocols/ABC para permitir nuevas implementaciones sin modificar el cliente
   - Strategy pattern, plugin architecture
   - `X if shape == "circle": ... elif shape == "square": ...` (modificar para cada nuevo shape)
   - `OK shapes: list[Shape] = [Circle(...), Square(...)]; for s in shapes: s.area()` (extender con nuevas clases)

- [ ] **LSP** (Liskov Substitution): subtipos deben ser sustituibles por tipos base
   - Pre-condiciones no mas fuertes, post-condiciones no mas debiles
   - Invariantes del tipo base deben mantenerse en subtipos
   - `X class Square(Rectangle): def set_width(self, w): self._width = self._height = w` (rompe LSP)
   - `OK class Square(Rectangle): usa composicion o jerarquia separada`

- [ ] **ISP** (Interface Segregation): interfaces pequenas y especificas
   - `X interface Worker: def work(); def eat(); def sleep()` (cliente solo usa work)
   - `OK interface Workable: def work(); interface Feedable: def eat(); interface Sleepable: def sleep()`

- [ ] **DIP** (Dependency Inversion): depender de abstracciones
   - Inyectar dependencias via `__init__` (no instanciar dentro)
   - Usar Protocol/ABC para tipos
   - `X class UserService: def __init__(self): self.db = PostgresDB()` (acoplado a concrecion)
   - `OK class UserService: def __init__(self, db: DatabaseInterface): self._db = db` (depende de abstraccion)

### MAG - Magic Numbers / Constantes

- [ ] **Cero literales magicos** en codigo de produccion
- [ ] **Constantes a nivel de modulo** (no dentro de funciones, salvo que sean realmente locales)
- [ ] **Tablas de lookup** en lugar de if-elif-else chains
   - `X if status == 1: ... elif status == 2: ... elif status == 3: ...`
   - `OK STATUS_HANDLER = {1: handle_active, 2: handle_pending, 3: handle_done}; STATUS_HANDLER[status]()`

- [ ] **`Enum` para valores discretos** (no usar int/str magicos)
   - `X if role == "admin"` -> `OK if role == Role.ADMIN`

- [ ] **Constantes con unidades en el nombre**:
   - `X TIMEOUT = 30` -> `OK TIMEOUT_SECONDS = 30`
   - `X SIZE = 1024` -> `OK SIZE_BYTES = 1024`

- [ ] **Constantes agrupadas** en un modulo dedicado (`constants.py`, `config.py`)
- [ ] **Excepciones validas** (literales OK sin nombrar):
   - `0`, `1`, `-1`, `""`, `[]`, `{}` (obvios en contexto)
   - `math.pi`, `math.e` (constantes matematicas ya nombradas)
   - Indices: `arr[0]`, `arr[-1]`

- [ ] **Validacion en CI**: ruff `RUF` con reglas de magic numbers (custom rule)
- [ ] **Ejemplos**:
   - `X if user.age >= 18:` -> `OK LEGAL_AGE = 18; if user.age >= LEGAL_AGE:`
   - `X time.sleep(0.5)` -> `OK RETRY_BACKOFF_SECONDS = 0.5; time.sleep(RETRY_BACKOFF_SECONDS)`
   - `X return x * 1024 * 1024` -> `OK BYTES_PER_MB = 1024 * 1024; return x * BYTES_PER_MB`

### FSZ - Function Size

- [ ] **MAX 30 lineas por funcion** (excluyendo docstring)
- [ ] **Una funcion = una responsabilidad** (single level of abstraction)
- [ ] **Guard clauses tempranas** (return antes que if-else anidados)
   - `X if user: if user.active: if user.has_perm: do_thing()` (3 niveles)
   - `OK if not user: return; if not user.active: return; if not user.has_perm: return; do_thing()` (3 lineas planas)

- [ ] **Extraer helpers** cuando la funcion crece:
   - Helpers privados (`_helper_*` con prefijo `_`)
   - Funciones puras (mismo input = mismo output)

- [ ] **Parametros**: max 4-5. Si mas, usar dataclass de input:
   - `X def create_user(name, email, age, role, team, manager)` (6 params)
   - `OK @dataclass class UserInput: name: str; email: str; ...; def create_user(inp: UserInput)`

- [ ] **Cyclomatic complexity < 10** (medible con `radon` o `mccabe`)
- [ ] **Return temprano** (early return) sobre else anidados
- [ ] **Si el nombre tiene "and" u "or"**: dividir
   - `X def validate_and_save(data)` -> `OK def validate(data); def save(data)`

- [ ] **Validacion automatica**:
   - ruff: max 30 lineas por funcion (configurable)
   - radon: cyclomatic complexity < 10
   - Code review: si >30 lineas, refactorizar antes de merge

- [ ] **Excepciones validas** (funciones largas permitidas):
   - Switch statements con muchos casos (usar lookup table en su lugar)
   - Funciones main con CLI parsing (aceptable)
   - Funciones con tablas de datos hardcoded (raro, preferir data files)

- [ ] **Ejemplo de refactorizacion**:
   - `X def process(data): if data.valid: result = compute(data); if result > 0: save(result); log(result); return result; return None` (8 lineas, 4 responsabilidades)
   - `OK def process(data: Data) -> Result | None: if not data.valid: return None; result = _compute(data); _save(result); _log(result); return result`

---

### NAM - Naming Convention (Clean Code)

- [ ] **Codigo en INGLES** (variables, funciones, clases) + **documentacion en ESPANOL** (docstrings, comentarios, README)
- [ ] **Archivos Python**:
   - Modulos/scripts: `snake_case.py` (`user_manager.py`, `vector_store_adapter.py`)
   - Paquetes (directorios): `PascalCase/` (`memory_rag/`, `orchestrator/`)
   - Tests: `test_<modulo>.py` refleja archivo fuente (`test_user_manager.py`)
   - Documentacion: `kebab-case.md` (`api-design.md`, `getting-started.md`)
   - Config/data: `kebab-case.yaml` o `snake_case.json`

- [ ] **TOOLING - Scripts temporales y herramientas (ADR-0076)**:
   - Scripts temporales/one-off: **Python** (`uv run -- python -c "..."`) o **bash** (`.sh`) â€” NUNCA PowerShell: corrompe UTF-8 (mojibake en acentos ES `Ã¡â†’ÃƒÂ¡`, emojis `ðŸš€â†’?-*`), y su sintaxis de pipelines es no-portable.
   - Herramientas Linux-first: `rg` (ripgrep), `bash`, `awk`, `jq` â€” portables y deterministas; el texto ES/UTF-8 viaja intacto.
   - Si es inevitable leer/escribir texto con PowerShell: forzar `$OutputEncoding = [Console]::OutputEncoding = [Text.Encoding]::UTF8` y verificar el resultado (VER).
   - Wrappers de reduccion de output: `rtk` (Rust Token Killer, -60-90% output bash) y `tgrep` (Microsoft, trigram-indexed) cuando el binario este disponible (opt-in, passthrough si falta).

- [ ] __Funciones y metodos__: `snake_case` con verbo + accion:
   - `get_user_by_id()`, `set_cache_size()`, `compute_score()`, `validate_input()`
   - `is_empty()`, `has_children()`, `can_proceed()` (retornan bool)
   - `parse_query()`, `transform_result()`, `build_index()`
   - Prefijos utiles: `get_`, `set_`, `add_`, `remove_`, `update_`, `find_`, `parse_`, `format_`, `compute_`, `validate_`, `is_`, `has_`, `can_`, `should_`

- [ ] __Variables__: `snake_case` descriptivo:
   - `user_count`, `max_retries`, `default_timeout`, `api_key` (no `n`, `cnt`, `t`, `k`)
   - Booleanos: prefijo `is_`, `has_`, `can_`, `should_` (`is_active`, `has_errors`, `can_retry`)
   - Constantes: `UPPER_SNAKE_CASE` (`MAX_RETRIES = 3`, `DEFAULT_TIMEOUT = 30.0`)
   - **NO magic numbers**: si un valor es literal, nombrar constante con significado
   - **NO single letters** (excepto `i`, `j`, `k` para indices de loop; `e`, `ex` para exceptions; `T` para TypeVar; `f` para file handle; `df` para DataFrame)

- [ ] **Clases**: `PascalCase`, **sustantivos** (NO verbos):
   - `UserManager`, `VectorStoreAdapter`, `HedgeFund` (no `DoHedgeFund`)
   - Dataclasses: `UserProfile`, `TaskSpec`, `KnowledgeRecord`
   - Exceptions: `ValueError`, `UserNotFoundError` (terminan en `Error`/`Exception`)
   - Mixins/abstract: `Serializable` (sin sufijo `Base` o `Abstract` salvo necesario)
   - **Interfaces** (ABC): prefijo `I` es opcional; preferir nombre descriptivo (`Cache` sobre `ICache`)

- [ ] **Modulos/paquetes**: cortos, lowercase, sin separadores:
   - `user.py` (no `user_manager_module.py`)
   - Evitar prefijo `mod_` o sufijo `_module`
   - Un solo concepto por modulo

- [ ] __Tests__: `test_<funcionalidad>_<escenario>_<esperado>`:
   - `test_validate_email_with_invalid_format_returns_false`
   - `test_user_creation_with_duplicate_id_raises_conflict`

- [ ] __Privado (Python)__: prefijo `_`:
   - `_internal_cache`, `_compute_helper()`
   - __NO `__dunder__`__ salvo metodos magicos reales (`__init__`, `__repr__`)

- [ ] **Constantes vs variables**:
   - Si cambia runtime, es variable (`max_retries` configurable)
   - Si nunca cambia, es constante (`DEFAULT_PORT = 8080`)
   - Magic numbers SIEMPRE con nombre: `if timeout > DEFAULT_TIMEOUT:` (no `if timeout > 30:`)

- [ ] **NO usar**:
   - Hungarian notation: `str_name`, `i_count`, `b_is_active` (obsoleto desde 1990s)
   - Single letters excepto casos canonicos
   - Abreviaciones no-standard: `mgr` (usar `manager`), `tmp` (usar `temp` o nombre completo)
   - Prefijos redundantes: `class CUser` (redundante)
   - Nombres con numero: `data1`, `data2` (usar nombre semantico)

- [ ] **Refactorizacion** (cuando el nombre necesita comentario):
   - `X user_data = ...  # parsed user` -> `OK parsed_user = ...`
   - `X process(data, flag=False)` -> `OK process(data, validate_schema=True)`
   - `X calc(x, y, mode)` -> `OK compute_distance(x, y, metric="euclidean")`

- [ ] **Bilinguismo** (proyecto SWARMIND):
   - Identificadores de codigo: INGLES (`compute_score`, `user_count`)
   - Mensajes de error para developers: INGLES (`logger.error("Failed to load user")`)
   - Mensajes para usuario final / docs: ESPANOL (`"No se pudo cargar el usuario"`)
   - Comments inline: ESPANOL (`# Incrementar contador de reintentos`)
   - Docstrings: ESPANOL con secciones Args/Returns/Raises

- [ ] **Validacion automatica** (post-generacion):
   - ruff reglas `N` (pep8-naming) activadas en CI
   - Linter rechaza: single letters fuera de loops, magic numbers en tests, Hungarian notation
   - Code review: si el nombre del modulo/funcion necesita explicacion, se rechaza

---

- [ ] **Skills que aplican esta regla por defecto**: builder, scientist, guardian, evolve

---

> Fuente unica: `.opencode/core/base_principles.md` (N1+N2) + `.opencode/core/base_principles_full.md` (N3 bajo demanda).
> FDE + EVO integrados: `.opencode/core/fde_principles.md` para FDE completo, `.opencode/core/evolve_loop.py` para el loop autonomo.
