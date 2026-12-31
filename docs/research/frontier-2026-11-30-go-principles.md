# Frontier Research — Filosofía de ingeniería de Go aplicada a los principios universales (2026-11-30)

- **Entrada:** `core-quant-engine/specs/go-engineering-philosophy.md` (10
  principios GO1..GO10 atados a gates de CQE) + tarea explícita: adaptarlos a
  los principios universales de SWARMIND con método frontera y KISS.
- **Skill:** `frontier-engineering` (load → research → design → spec → TDD →
  docs).
- **Dueño:** `.opencode/core/base_principles*.md` + `harness/tests/test_principles_*`.

## 1. Load (activos auditados)

| Activo | Qué aporta | Decisión |
|---|---|---|
| `.opencode/core/base_principles.md` | SSOT N1 (47 códigos, 4 138 chars) + N2 + N3 | se edita |
| `.opencode/core/base_principles.min.md` | N1 para modelos 9B (ctx 16K) | se edita (misma línea, KISS) |
| `.opencode/core/base_principles_full.md` | solo N3 (anti-drift: sin N1/N2) | solo `version` |
| `AGENTS.md` §SMP | 10 principios de simplicidad destilados del write-path | no se duplica |
| `harness/tests/test_principles_fdd.py` | biyección N1↔taxonomía, 47 códigos, v4.0.0, ≤60 líneas | contrato a actualizar |
| `harness/tests/test_principles_integrity.py` | drift N1 base==min, versión, token obsoleto | invariante |
| `harness/tests/test_principles_full_drift.py` | `_full.md` sin N1/N2 y versión == base | invariante |
| `harness/context/principles_guard.py` | parser N1 + taxonomía + alias degradados | reutilizar (IDP) |
| Memoria (catálogo) | Go at Google, Go Proverbs, Less is exponentially more, Code Review Comments ya indexados | base del research |

**IDP:** no se crea un archivo de principios nuevo ni un skill `go-philosophy`;
se extiende la SSOT existente (una sola puerta, `DEC`).

## 2. Research SOTA — fuentes leídas (2026-11-30)

| Fuente | URL | Aporte |
|---|---|---|
| Go Proverbs | https://go-proverbs.github.io/ | «Clear is better than clever», «A little copying is better than a little dependency», «The bigger the interface, the weaker the abstraction», «Gofmt's style is no one's favorite, yet gofmt is everyone's favorite», «Errors are values», «Don't panic» |
| Go at Google (SPLASH 2012) | https://go.dev/talks/2012/splash.article | La simplicidad como decisión de ingeniería: menos features, más convenciones; el formato y el tooling eliminan discusión |
| Less is exponentially more (Pike, 2012) | https://commandcenter.blogspot.com/2012/06/less-is-exponentially-more.html | El coste de una feature crece de forma exponencial con cada combinación que habilita |
| Go FAQ | https://go.dev/doc/faq | Ortogonalidad y composición; errores explícitos; ausencia deliberada de features |
| Go Code Review Comments | https://go.dev/wiki/CodeReviewComments | Convenciones verificables en review (nombres, errores, contexto, interfaces pequeñas) |

**No objetivos explícitos (AC-GO3):** no se importan features del lenguaje
(goroutines, GC, interfaces implícitas, `gofmt` propio). Se adapta **solo la
metodología**.

## 3. Hipótesis

Criterios: valor de adherencia (¿cambia una decisión?), coste de contexto,
verificabilidad (¿hay gate?), riesgo de duplicación (IDP) y reproducibilidad.

| H | Hipótesis | Adherencia | Coste ctx | Verificable | IDP | Veredicto |
|---|---|---|---|---|---|---|
| H1 | Añadir **4 códigos delta** (CLR, ORT, STD, AUT) al N1 + taxonomía + tests | Alta: cubren los proverbios sin duplicar | +4 líneas (~+300 chars, +7 %) | Sí: biyección + drift + presupuesto | Sí (no hay código equivalente) | **Aceptada** |
| H2 | Portar GO1..GO10 literales | Baja: 6/10 ya existen (SPE, DEC, CMP, ERR, SVE, GATE) | +10 líneas y prosa | Sí, pero duplica IDs | No (viola una puerta por regla) | **Rechazada** |
| H3 | Solo un anexo en `AGENTS.md` (patrón SMP) | Media | ~200 tokens | No: el anexo no entra en la biyección ni en los tests de drift | Parcial | **Rechazada** como único canal; SMP ya cubre el proceso táctico |
| H4 | Reescribir el N1 entero con la filosofía Go | Media | Riesgo de perder códigos ganados (FDD, ASI06, etc.) | Sí | Rompe continuidad | **Rechazada** |
| H5 | Skill `go-philosophy` separado | Baja (se olvida) | Duplica doctrina | No | No | **Rechazada** |

**Regla KISS aplicada:** de 22 proverbios y 10 principios GO, solo **4** son
deltas reales; el resto se mapea a códigos existentes y se documenta (no se
duplica). Menos código nuevo, misma cobertura.

## 4. Mapeo GO1..GO10 → códigos SWARMIND

| Go (CQE) | Principio | Código SWARMIND | ¿Delta? |
|---|---|---|---|
| GO1 | Problema medible primero | `FDE` + `RSF` + `SPE` | no |
| GO2 | Spec antes que código | `SPE` | no |
| GO3 | Registrar alternativas descartadas | `DEC` (+ `FAIL`) | no |
| GO4 | No congelar API mediocre | `SVE` + `DEC` | no |
| GO5 | Simplicidad y ortogonalidad | `ARQ` (KISS) + **`ORT`** | **sí (ORT)** |
| GO6 | Composición sobre jerarquía | `CMP` + `SOL` | no |
| GO7 | Errores como valores | `ERR` + `FST` | no |
| GO8 | Tooling determinista | **`AUT`** | **sí (AUT)** |
| GO9 | Compatibilidad aditiva | `SVE` | no |
| GO10 | «Do less»: declarar lo no aplicado | `DEC` + `GATE` | no (documentado) |
| — | Claridad > astucia | **`CLR`** | **sí (CLR)** |
| — | Copiar poco > depender mucho | **`STD`** | **sí (STD)** |

## 5. Gap analysis (IDP)

| Capacidad | Estado | Gap |
|---|---|---|
| Claridad sobre astucia | `NAM`/`FSZ` hablan de forma, no de criterio | falta un criterio citable |
| Ortogonalidad / interfaces pequeñas | `SOL`/`CMP` cubren SOLID y herencia | falta «una pieza combinable, interfaces pequeñas» |
| Dependencias | `UPG` empuja a actualizar/migrar | falta el contrapeso: stdlib primero, dependencia justificada |
| Tooling determinista | gates existen (`ruff`, `xtask`) | falta el principio que prohíbe debatir formato en review |

## 6. Diseño (y complejidad)

- Añadir 4 líneas N1 densas (una regla atómica por línea) en `base` y `min`.
- Añadir los 4 códigos a la tabla de taxonomía (ARC×3, PRC×1): biyección
  51 ↔ 51.
- Subir versión 4.0.0 → **4.1.0** (minor: códigos nuevos, sin romper alias).
- Test nuevo `test_principles_go.py`: códigos + keywords + presupuesto
  (≤60 líneas y ≤4 500 chars) + mapeo GO1..GO10 en la spec.
- Mutantes: borrar `CLR` del N1 → biyección y test fallan; duplicar `STD` en dos
  categorías → biyección falla.

Complejidad: **O(1)** en runtime (cambio documental) y **O(C)** en el checker
(C = 51 códigos). Coste de contexto: +≈300 chars en N1 (medido antes/después).
No hay ruta de datos nueva ni se declara una mejora `O(n²)→O(n)` inexistente.

## 7. Fuentes verificadas

- https://go-proverbs.github.io/
- https://go.dev/talks/2012/splash.article
- https://commandcenter.blogspot.com/2012/06/less-is-exponentially-more.html
- https://go.dev/doc/faq
- https://go.dev/wiki/CodeReviewComments

`[UNVERIFIED]`: «A Philosophy of Software Design» (Ousterhout) y «Simple Made
Easy» (Hickey) se citan solo como contexto cultural; no se usan como evidencia
de una decisión de este ciclo.

## 8. Actualización 2026-12-23 — `LBM` (*Less can be more*)

Se agrega el contrato Go `LBM: Less can be more | la minima que cumple` al N1
(categoría `ARC`); N1 pasa a **52 códigos** y versión **4.2.0** (minor aditivo,
idéntica en base/min/full), respetando el presupuesto N1 (<=60 líneas y
<=4 500 chars; se compactaron `UPG` y `FND` sin perder su intención). Tests:
`test_principles_go.py` (AC-GO1..6 con `LBM`), `test_principles_fdd.py`
(biyección 52) y `test_principles_integrity.py` (anti-drift).
