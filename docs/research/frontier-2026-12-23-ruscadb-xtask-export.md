# Frontier 2026-12-23 — Export RuscaDB: xtask guardián y trinquetes

> **Origen**: sesión `frontier-engineering` en RuscaDB `feat/heavy-gaps`
> (commits `b661c1d`, `1383307`, `6c2f257`, `6d53df6`).
> **Destino**: SWARMIND (`harness/`, `scripts/` y
> `Baseline-Architecture-Repo/xtask`). Solo exportación documental; sin
> cambios de código ni commits en SWARMIND.

## 1. Fuentes leídas (SOTA)

- Clippy lint configuration — umbrales `cognitive-complexity-threshold` (25),
  `too-many-lines-threshold` (100), `allow-unwrap-in-tests`,
  `allow-expect-in-tests`: https://doc.rust-lang.org/clippy/lint_configuration.html
- Rust API Guidelines — C-GOOD-ERR, C-QUESTION-MARK, C-FAILURE:
  https://rust-lang.github.io/api-guidelines/checklist.html
- Martin Fowler, foreword Evolutionary Architecture (fitness functions):
  https://martinfowler.com/articles/evo-arch-forward.html
- Thoughtworks, Fitness function-driven development:
  https://www.thoughtworks.com/insights/articles/fitness-function-driven-development
- cargo-mutants: https://mutants.rs/
- cargo-semver-checks: https://github.com/obi1kenobi/cargo-semver-checks
- Rust Reference, conditional compilation:
  https://doc.rust-lang.org/reference/conditional-compilation.html

## 2. Qué se implementó en RuscaDB (evidencia)

| Guard | Diseño | Evidencia |
|---|---|---|
| `check-complexity [--update]` | `L(f)` y `C(f)=1+decisiones+&&+\|\|+?`; umbral 60/10; baseline `ruta::nombre#ordinal\|L\|C`; saneado de comments/strings/raw strings/char; mascara `cfg(test)` | 157 -> **128** funciones; 19 entradas cerradas; test `test_ac_0262_01/02`, `test_ac_0263_01` |
| `check-hygiene` | prohíbe `unwrap`/`expect`/`panic!`/`todo!`/`unimplemented!`/`dbg!` en producción | 0 marcadores en 223 ficheros; lints workspace `deny` |
| `check-duplication [--update]` | ventana 12 líneas normalizadas FNV-1a, bloque máximo no solapado, baseline por par de ficheros | 3 -> **0** pares; test `test_ac_0263_02` |
| `api-manifest --check` | baseline JSON versionado; bloquea removed/signature_changed/deprecated; altas compatibles pasan | `api-baseline.json` 1941 líneas; cableado en `ci.yml`, `release.yml`, `AGENTS.md`, `verification.md`, `release-checklist.md` |
| `check-features` | `FEATURES` == claves de `[features]`, sin duplicados, `default` e implicaciones válidas | 77 features; test `test_ac_0262_04` |

Evidencia de tests y gates:

- `cargo test -p xtask`: 66 unit + 37 integración, 0 fallos.
- `cargo test -p ruscadb --lib`: 379 passed; `cargo test -p ruscadb-ffi -- --test-threads=1` OK.
- `cargo clippy --workspace --all-targets --all-features -- -D warnings`: OK.
- `cargo xtask check-complexity/duplication/hygiene/features`, `check-size`,
  `check-architecture`, `check-unsafe`, `check-specs/trace/contract/audit`,
  `check_docs.py`, `check_ci_config.py`: OK.
- Mutación acotada: `hygiene.rs` 1 caught; `duplication.rs` shard 1/8:
  19 mutantes -> 13 caught, 5 missed, 1 unviable (72,2 % sobre 18 evaluables;
  misses en `len < 6`, `||`, `is_trivial -> false`).
- Limitación local: `cargo test --workspace --all-features --locked` no terminó
  en 3 intentos (reinicios del servidor durante el enlace datafusion +
  integración); CI es la fuente de verdad.

## 3. Gap analysis y aplicabilidad a SWARMIND

| Mecanismo | Aplicación en SWARMIND | Nota |
|---|---|---|
| Ratchet con baseline solo-baja | `harness/quality/` y `scripts/` (complejidad, limpieza, duplicación) | El patrón ya existe en `scripts/plan.py`/gates; falta extender y escribir baselines versionados |
| Saneado textual antes de contar | Evita falsos positivos en docstrings, strings y tests | En Python: `tokenize`/`ast` o strip de comments/strings; no usar regex cruda |
| Funciones clave estables | Clave `ruta::nombre#ordinal`/par de ficheros | Evita fallos por shifts de línea |
| Lints en `deny` | Ruff/mypy/pytest ya en CI; convertir warnings de higiene en error | No duplicar `ruff`, `mypy`, `pytest`, `cargo-deny` |
| API/manifest baseline | `xtask` de `Baseline-Architecture-Repo` ya tiene `ratchet`/`trace`/`drift`; añadir `api-manifest --check` | Reutilizar `quality_baseline.json`, no crear segundo protocolo |
| Mutación sharded | `cargo-mutants`/mutación Python ya en CI; usar `--shard` y `--in-diff` | No meter mutación full en gate local |
| Evitar duplicación de gates | coverage/branch y supply chain se quedan en sus jobs | Un wrapper solo si unifica salida offline |

## 4. Decisiones y no aplicado

- **No se portó** el código Rust de RuscaDB a SWARMIND: el lenguaje y los
  gates son distintos; el entregable es el método, la fórmula y los tests.
- **No se tocó** `Baseline-Architecture-Repo/` ni `harness/`; este research y
  el spec `ruscadb-xtask-guardian-export-2026-12-23.md` son la entrada para
  que SWARMIND planifique el ciclo.
- **Pendiente en RuscaDB**: 128 funciones restantes del baseline y los 5
  mutantes missed de `duplication.rs`; el loop de burn-down sigue guiado por
  `--update`.
