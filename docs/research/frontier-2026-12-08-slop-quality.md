# Frontier Research — Calidad a velocidad de agente: la pirámide de confianza (2026-12-08)

- **Entrada:** charla *All Code Is Slop (Except Mine)* — Lauren Tan (SpaceXSI),
  AI Engineer Code Summit 2026
  (https://ai.engineer/talks/O_zcc6Xl12g-all-code-is-slop-except-mine).
- **Skill:** `frontier-engineering` (load → research → design → spec → TDD →
  docs).
- **Alcance:** solo SWARMIND. Lo que otros repos necesiten se documenta como
  spec en su carpeta (regla de sesión).

## 1. Load (activos auditados, IDP)

| Activo | Qué aporta | Decisión |
|---|---|---|
| `harness/guardrails/` | reglas de contenido/tool (prompt injection, PII) | no reutilizar: otro dominio |
| `harness/validation/` | blind review, fix evidence, PBT/mutación | reutilizar conceptos |
| `scripts/xtask.py` | 15 gates deterministas | integrar el check nuevo si no hay deuda |
| `AGENTS.md` §SMP | simplicidad, unidad por lote, «lo no viable se documenta» | base para el diseño |
| `harness/tests/test_fix_evidence.py` | patrón de evidencia de fix | reutilizar el concepto |
| Memoria (catálogo) | Go at Google, Go Proverbs, FDD, blind review | contexto |

No existía un mapa de features ejecutable ni un conversor de correcciones
recurrentes en checks: **hueco real, no duplicado**.

## 2. La charla (leída)

Tesis: a 3 000 PRs/mes, el tiempo de ingeniería debe ir a las capas que escalan.

**Pirámide inversa de confianza** (de más ancha a más estrecha):

1. **Diseño del codebase / API**: hacer que el error sea difícil de expresar.
2. **Análisis estático / lint**: el agente lee el diagnóstico en el punto de
   violación.
3. **Tipos, compilador, tests**.
4. **Verificación en runtime / formal** (TLA+, Lean, PBT como Bombadil).
5. **Prosa** (reglas, skills): solo para lo que exige juicio; es la punta.

Ideas operativas:

- **Cada comentario recurrente de review** se convierte en una edición de API
  (imposible equivocarse) o en un check que dice qué arreglar.
- **El repositorio enseña**: un workaround se copia; el agente aprende del
  ejemplo. Limpiar código deprecado y convertir correcciones en checks.
- **Comentarios**: el equipo de Grok Bot prohibió ~99 % de comentarios porque
  envejecen y crean precedente; la guía vive en el diagnóstico del lint.
- **Mapa de features + driver CLI**: el agente sabe qué feature ejercitar y
  produce evidencia (screenshot, vídeo, snapshot) en vez de solo prosa.
- **Métricas dobles**: volumen (PRs) junto a tasa de reversión y experiencia
  (arranque, tecleo, navegación).

## 3. State of the art (fuentes verificadas)

| Fuente | URL | Aporte |
|---|---|---|
| Charla (transcripción/resumen) | https://ai.engineer/talks/O_zcc6Xl12g-all-code-is-slop-except-mine | pirámide inversa, comentarios→lint, feature map, métricas dobles |
| Video (metadatos) | https://www.youtube.com/oembed?url=https://www.youtube.com/watch?v=O_zcc6Xl12g&format=json | título/autor verificados |
| Bombadil | https://github.com/antithesishq/bombadil | PBT para UIs (propiedades sobre secuencias de interacción) |
| Hypothesis | https://hypothesis.readthedocs.io/en/latest/ | PBT en Python: invariantes sobre entradas generadas |
| Google eng-practices | https://google.github.io/eng-practices/review/ | review orientado a lo que mejora el código, no a prosa |
| TLA+ (Lamport) | https://lamport.azurewebsites.net/tla/tla.html | model checking de flujos, complemento de los tests |

## 4. Hipótesis

Criterios: escala (¿mejora al crecer el volumen?), coste, determinismo,
verificabilidad y riesgo de ruido.

| H | Hipótesis | Escala | Coste | Determinista | Verificable | Veredicto |
|---|---|---|---|---|---|---|
| H1 | Convertir correcciones recurrentes en **checks con diagnóstico accionable** (WHAT/WHY/WHERE/FIX) | Alta: no consume review humano | O(L·R) por diff | Sí | Sí (exit code) | **Aceptada** |
| H2 | **Mapa de features** ejecutable + driver que emite evidencia (exit, hash de stdout, duración) | Alta: el agente verifica sin humano | O(1) por feature | Sí (sin timestamps en el render) | Sí | **Aceptada** |
| H3 | Prohibir comentarios por completo (regla 99 %) | Media | 0 | No: «comentario justificado» es subjetivo | No | **Rechazada** (se adopta un umbral determinista: bloques de comentario largos → mover rationale a docstring/spec) |
| H4 | Añadir TLA+/Lean al harness | Baja: el harness no tiene flujos distribuidos ni algoritmos crípticos | Alto | Sí | Difícil | **Aplazada** (`dual_verify` + PBT cubren el caso actual) |
| H5 | Scorecard PRs vs revert rate como gate | Media | Medio (git + failure registry) | Parcial | Sí | **Aplazada**: requiere historial limpio de reversiones |

## 5. Gap analysis

| Capacidad de la charla | Estado en SWARMIND | Gap |
|---|---|---|
| Corrección → check con diagnóstico | `review_rules` no existe; el conocimiento vive en prosa (AGENTS, skills) | crear motor + reglas + CLI |
| Feature map ejecutable | no existe; los tests no dicen «cómo ejercitar la feature» | crear mapa + driver + evidencia |
| Evidencia de runtime | `blind_review` redacta diffs, no ejecuta features | evidencia estructurada |
| Comentarios que envejecen | DOC exige docstrings (contrato) pero no mide bloques de comentario | regla determinista de bloque largo |
| Métricas dobles | `latency_stats` + `failure_registry` existen por separado | scorecard (aplazado) |

## 6. Diseño (resumen)

- `harness/quality/review_rules.py`: `EnforcementLayer`, `ReviewRule`,
  `Finding`, `DEFAULT_RULES` (6 reglas), `scan_text`, `scan_paths`,
  `render_findings`. Regex lineales, sin AST (KISS), `O(L·R)`.
- `harness/quality/feature_map.py`: `Feature`, `EvidenceBundle`,
  `load_feature_map`, `run_feature(feature, runner)` (runner inyectable),
  `render_evidence` (determinista, sin fecha ni host).
- CLIs `scripts/review_rules.py` y `scripts/feature_check.py` (exit 0/1/2).
- Sin dependencias nuevas.

## 7. Fuentes y límites

`[UNVERIFIED]`: cifras exactas de la charla (3 000 PRs, 99 % de comentarios)
provienen del resumen público, no del video completo; se citan como contexto,
no como métrica de este repo. El resto de afirmaciones técnicas se apoya en las
fuentes de la tabla.

---

# Anexo — pstack: la metodología completa (2026-12-08, misma sesión)

Entrada adicional: `https://github.com/cursor/plugins/tree/main/pstack`,
`https://cursor.com/marketplace/cursor/pstack`,
`https://github.com/michael-denyer/pstack-claude`,
`https://erictechpro.github.io/super-board/pstack/`,
`https://www.youtube.com/live/4wBVuj2an8E` (Eric Tech, *Pstack: How a Cursor
Engineer Ships Code With AI*) y el canal `@EricWTech`.

## A1. Qué es pstack

Stack de skills de Lauren Tan (Cursor) para trabajo riguroso con agentes:
«if you want to go fast, go deep first»; el objetivo es **escribir menos código
y de más calidad**, con paralelismo confiable. Se instala como plugin de Cursor
(60 skills, 2 subagentes) y tiene ports a Claude Code/Codex/OpenCode
(`pstack-claude`, 5.4k estrellas).

Mecánica central:

| Pieza | Qué hace |
|---|---|
| `/poteto-mode` | router: lee el goal, elige uno de **22 playbooks** y ejecuta los skills como pasos |
| **24 principios** con nombre | se citan en la respuesta junto a la decisión que cambiaron; no se invocan, se usan para dirigir |
| `worker.md` | reglas para todo subagente: barra declarada, no bloquear al humano en lo reversible, PR listo (no draft), cuerpo ≤40 líneas |
| `create-formal-verification-skill` | elige la propiedad más riesgosa y la verifica con TLA+/Lean/Kani, dejando un skill reutilizable |
| `create-verification-skill` | monta el flujo E2E real (levantar app, DB, servidores, dirigir conducta, evidencia, cleanup) |
| `unslop` / `no-comments` | prosa sin relleno; comentarios eliminados salvo contrato |
| `arena` / `interrogate` | N candidatos en paralelo, se elige base y se injertan las mejores partes; un juez compara |
| `blast-radius` | qué puede romper el cambio fuera del diff, probado con código real |

## A2. Los 24 principios y su mapa a SWARMIND

| Principio pstack | Regla (resumen) | Código(s) SWARMIND |
|---|---|---|
| Laziness Protocol | borrar y hacer el cambio más pequeño que resuelve | `ARQ`, `CMP` |
| Foundational Thinking | elegir las estructuras de datos antes de la lógica | `CPD`, `DOM` |
| Redesign from First Principles | integrar el requisito como si hubiera estado desde el día 1 | `DEC`, `ARQ` |
| Attack the Premise | escribir la premisa común de ≥2 fixes fallidos y probarla | `ADV`, `FAIL` |
| Subtract Before You Add | quitar peso muerto antes de construir encima | `ARQ`, `ATM` |
| Minimize Reader Load | menos capas y estado oculto para el lector | `CLR`, `FSZ` |
| Outcome-Oriented Execution | converger al diseño objetivo, no a compatibilidades desechables | `FDE`, `DEC` |
| Experience First | el resultado del usuario por encima de la comodidad de implementación | `FDE` |
| Exhaust the Design Space | 2-3 prototipos cuando no hay precedente | `EDV`, `ADV` |
| Build the Lever | construir el script que hace o prueba el trabajo (re-ejecutable) | `AUT`, `TST` |
| Model the Domain | reglas repetidas en una estructura, no en condicionales dispersos | `DOM`, `DEC` |
| Boundary Discipline | validar en el borde y confiar en tipos internos | `VAL`, `CLA` |
| Type System Discipline | hacer ilegal el estado ilegal | `TYP`, `VAL` |
| Make Operations Idempotent | los reintentos convergen al mismo estado | `IDP` |
| Migrate Callers Then Delete Legacy APIs | migrar y borrar en una ola | `ATM`, `DEC` |
| Separate Before Serializing Shared State | quitar el sharing antes de añadir coordinación | `OWN`, `SBX` |
| Prove It Works | verificar el artefacto real, no un proxy | `GATE`, `EDV` |
| Fix Root Causes | reproducir y trazar la causa antes de cambiar código | `FAIL`, `FST` |
| Sequence Work into Verifiable Units | cada unidad termina en un check | `ATM`, `HIT` |
| Test Behavior, Not Implementation | el test falla cuando cambia la conducta observable, no los internos | `AAA`, `TST` |
| Explain the Number | nombrar qué limita la métrica antes de creerla | `EDV`, `GATE` |
| Guard the Context Window | lectura masiva a subagentes; hallazgos al chat principal | `CEN`, `TKN` |
| Never Block on the Human | avanzar en lo reversible y presentar el resultado | `FDE`, `FRC` |
| Encode Lessons in Structure | convertir consejo repetido 2 veces en lint/check/script | `AUT`, `AGR` |

**Conclusión de integración (KISS):** 24/24 principios tienen código N1
existente; no hace falta añadir doctrina. Lo que falta en SWARMIND es el
**router por intención** (playbooks) y la **trazabilidad principio→código**, que
se implementan como datos + funciones puras (`harness/quality/playbooks.py` y
`harness/quality/principles.py`), no como 24 skills nuevas.

## A3. Video de Eric Tech (4wBVuj2an8E) y canal @EricWTech

Recorrido de pstack por las 6 etapas del SDLC:

1. **Plan**: `how` / `why` / `teach` (entender el código antes de tocarlo);
   `figure-out` + `show-me-your-work` (partir el trabajo y registrar
   decisiones). pstack **no** tiene skill de planificación a propósito.
2. **Design**: `architect` dispara `arena` (varios modelos/agentes compiten) e
   `interrogate` (juez que agrega lo mejor de cada propuesta).
3. **Build**: TDD, `unslop`, `no-comments`.
4. **Test**: `create-verification-skill` (E2E real: entorno, DB, servidores,
   driving, evidencia, cleanup), `swarm` (varios agentes por partes),
   `attack-the-diff` (modelos intentan romper el cambio) y revisión
   «thermonuclear» de calidad (simplificar más).
5. **Deploy**: PR «easy to review» y `shipping` (verifica el stack y aterriza
   de abajo hacia arriba).
6. **Maintain**: no cubierto.

Del canal, el patrón que se repite en sus revisiones: **contrastar stacks**
(pstack, Matt Pocock, Impeccable, security-audit) por etapas, medir qué etapa
queda vacía y exigir **evidencia** en cada lane. Su proyecto `super-board`
(board autónomo para Claude Code) añade: el tablero es el único estado, lanes
Build → QA → Review, `git-sync` con commits por cambio lógico y sin force-push,
y un estándar de escritura (commit `emoji [type] scope:`, PR con Problem ·
Solution · AC · Risk · Before/After).

## A4. Fuentes del anexo (verificadas)

- https://github.com/cursor/plugins/tree/main/pstack (README, guía, skills)
- https://cursor.com/marketplace/cursor/pstack
- https://github.com/michael-denyer/pstack-claude
- https://erictechpro.github.io/super-board/pstack/
- https://erictechpro.github.io/super-board/writing-standard/
- https://www.youtube.com/live/4wBVuj2an8E (metadatos y resumen público)
- https://www.youtube.com/@EricWTech/videos (página del canal: no expone listado
  sin JS; los temas se extraen de sus sitios y del video)
- https://raw.githubusercontent.com/cursor/plugins/main/pstack/docs/guide/08-principles.md

`[UNVERIFIED]`: el listado completo de videos del canal (YouTube no sirve el
listado sin JavaScript); se citan las piezas enlazadas por el propio autor
(super-board, pstack map, writing standard) en lugar de títulos individuales.
