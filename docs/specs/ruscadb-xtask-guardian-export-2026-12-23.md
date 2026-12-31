# SPEC — Export RuscaDB: xtask guardián y trinquetes (2026-12-23)

> **Origen**: RuscaDB `feat/heavy-gaps` commits `b661c1d`, `1383307`,
> `6c2f257`, `6d53df6` (SPEC-0261, SPEC-0262, SPEC-0263).
> **Estado**: export para planificación en SWARMIND; no modifica código.
> **Research asociado**:
> `docs/research/frontier-2026-12-23-ruscadb-xtask-export.md`.

## Outcome medible

SWARMIND dispone de una guía concreta para incorporar a su calidad/xtask los
mecanismos validados en RuscaDB:

1. `check-complexity [--update]`: umbral 60 líneas / 10 complejidad
   ciclomática simple, baseline solo-baja, escaneo de producción sin ruido de
   tests/strings/comments.
2. `check-hygiene`: 0 `unwrap`/`expect`/`panic!`/`todo!`/`unimplemented!`/
   `dbg!` en producción; lints `missing_docs`/`unwrap_used`/`expect_used` en
   `deny`.
3. `check-duplication [--update]`: ventana 12 líneas normalizadas por par de
   ficheros, baseline solo-baja.
4. `api-manifest --check api-baseline.json`: bloquea retiradas/cambios de
   firma/deprecaciones; altas compatibles pasan.
5. Wiring T1/release/docs y evidencia de mutación acotada.

## Contexto (evidencia RuscaDB)

- Baseline de complejidad: **157 -> 128** funciones; duplicación: **3 -> 0**
  pares; higiene: **0** marcadores en 223 ficheros; features: 77; API baseline
  1941 líneas.
- Tests: `cargo test -p xtask` 66 unit + 37 integración; `ruscadb --lib` 379;
  clippy workspace all-features `-D warnings` OK.
- Mutación acotada: `hygiene` 1/1 caught; `duplication` shard 1/8 = 13 caught,
  5 missed, 1 unviable (72,2 % sobre 18 evaluables).
- Límite local: `cargo test --workspace --all-features` completo no terminó
  por reinicios del servidor durante el enlace (datafusion + integración); CI
  es la fuente de verdad.

## Propuesta para SWARMIND

1. **Baseline-Architecture-Repo / xtask**: añadir subcomandos equivalentes a
   `check-complexity`, `check-hygiene`, `check-duplication` y
   `api-manifest --check` con baselines versionados y `--update` que rechaza
   subidas (no auto-inscribe).
2. **Harness Python**: portar las reglas a los gates existentes sin duplicar
   `ruff`/`mypy`/`pytest`/mutación: el valor es el **trinquete** (baseline solo
   baja y fallo accionable `archivo:linea`) y el saneado de strings/comments
   para no crear falsos positivos.
3. **Política de lints**: elevar a error los lints de higiene ya cubiertos por
   clippy/ruff en CI; documentar excepciones con motivo.
4. **Evitar duplicación de gates**: coverage/branch y `cargo-deny`/audit se
   quedan en sus jobs de CI; un wrapper xtask solo si unifica salida offline.
5. **Tests de contrato**: verificar que CI/release/docs invocan los gates y
   que los baselines existen; el gate de complejidad debe morderse ante una
   función nueva sobre umbral.

## Riesgos y mitigación

- **Escaner textual**: acepta falsos negativos; no sustituye AST/clippy. Se
  documenta la fórmula y se cubre con fixtures (raw strings, `cfg(test)` con
  `#[allow]` intermedio, char literals, `||` closure vs OR lógico).
- **Claves inestables**: usar `ruta::nombre#ordinal` (complejidad) y pares de
  ficheros (duplicación) para tolerar shifts de línea.
- **Deuda congelada**: 128 funciones siguen sobre umbral en RuscaDB; el
  baseline se quema en ciclos guiados por `--update`, no se sube el umbral.
- **Mutación**: los 5 missed de `duplication.rs` son bordes de normalización
  (`len < 6`, `||`, `is_trivial -> false`); añadir tests que los maten.

## Exit criteria

- `check-complexity`, `check-hygiene`, `check-duplication` y
  `api-manifest --check` cableados en CI/release y documentados.
- Baselines versionados (iniciales) y `--update` que solo baja.
- Tests de contrato + evidencia de mutación acotada en el research.

## Rollback

Borrar este spec y el research asociado; no hay cambios de código en SWARMIND
ni en Baseline-Architecture-Repo.
