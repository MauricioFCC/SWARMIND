# Adaptación del ciclo frontera al proyecto

Esta guía mantiene la esencia de `/frontera`: **investigación frontera con
fuentes**, **documentación del proyecto** y **metodología/principios base
universales**. Solo adapta el **stack, los comandos de verificación y la
ceremonia documental** a lo que realmente existe en el repositorio.

## 1. Detectar antes de ejecutar (fase Load)

Leer en este orden:

1. `AGENTS.md` más cercano (raíz y subproyectos; el más cercano manda).
2. `README.md` y árbol de `docs/` (guías, specs, research, decisiones).
3. Manifiestos y locks: `pyproject.toml`, `Cargo.toml`, `go.mod`,
   `package.json`, `pom.xml`, `build.gradle`, `*.csproj`, `Gemfile`,
   `composer.json`, `CMakeLists.txt`, `Makefile`, `justfile`, `Taskfile`.
4. CI (`.github/workflows/`, `.gitlab-ci.yml`, etc.) y hooks locales: ahí
   están los gates reales y versionados.
5. Estado git y convención de commits/ramas; `scripts/` locales solo si existen.

Registrar en el manifest de Load: lenguaje(s), gestor, gates reales, dónde
viven docs/specs/decisiones, si hay harness SWARMIND local/global y qué
herramientas faltan.

## 2. Matriz de stack → gates (solo si aplica)

| Stack | Gates típicos (detectar antes de ejecutar) |
|---|---|
| **Python** | `pytest`, `ruff`, `mypy`/`pyright`, cobertura; `python scripts/xtask.py` si existe (SWARMIND) |
| **Rust** | `cargo fmt --check`, `cargo clippy -- -D warnings`, `cargo test`; `cargo xtask`/workspace si existe |
| **JS/TS (JavaScript/TypeScript)** | scripts reales de `package.json` (`lint`, `test`, `typecheck`, `build`) con el gestor detectado (pnpm/npm/yarn/bun) |
| **Go** | `gofmt -l`, `go vet ./...`, `go test ./...`; `golangci-lint` solo si está configurado |
| **Java/Kotlin/C#** | `./gradlew test`, `mvn test`, `dotnet test`; linter/formatter solo si está en el repo |
| **Ruby/PHP/C/C++** | `bundle exec rspec/rake`, `phpunit`, `cmake --build` + `ctest`; usar también CI del repo |
| **Shell/IaC/SQL** | `shellcheck`, `terraform validate`, `sqlfluff` u homologo solo si existe; validar contratos/sintaxis |
| **Docs-only / research** | Sin TDD de código: validar enlaces, consistencia, citas y revisión; declarar gates no aplicables |

Regla de oro: **no ejecutes gates de un lenguaje que no existe en el repo**.
Si el tooling falta o no está instalado, no lo instales silenciosamente:
documenta `no aplicado` (motivo), usa el CI/config del proyecto o una
verificación mínima reproducible.

## 3. Situaciones especiales

- **Monorepo:** localizar el `AGENTS.md`/manifiesto del subproyecto tocado;
  ejecutar sus gates, no los del workspace completo por defecto.
- **Legacy sin tests:** escribir una prueba de caracterización/contrato si es
  viable; si no, documentar la verificación manual y la deuda.
- **Tarea no algorítmica** (API, refactor, UX, configuración, legal, docs):
  conservar diseño, trade-offs e invariantes; omitir `O(·)`/fórmulas salvo que
  el problema sea algorítmico o numérico, indicando el motivo.
- **Tarea documental:** Research → Design/Spec documental → validación de
  enlaces/estilo/consistencia; no forzar TDD de código.
- **SWARMIND:** usar `scripts/plan.py`, `scripts/feature_check.py`,
  `scripts/publish.py`, `scripts/knowledge_catalog.py` y `xtask` cuando existan.
- **Otro proyecto:** usar solo sus scripts/CI/AGENTS y la memoria disponible;
  `publish.py`/sync global solo si está presente o aplica.

## 4. Fases adaptadas sin perder esencia

1. **Load:** manifest de stack, activos, docs, specs, memoria e IDP.
2. **Research:** siempre `docs/research/frontier-<fecha>-<tema>.md` (o la
   carpeta de docs del proyecto); ≥3 hipótesis, fuentes leídas o
   `[UNVERIFIED]`, gap analysis.
3. **Design:** arquitectura, trade-offs, invariantes y matemáticas solo si
   aplican; justificar complejidad cuando importe.
4. **Spec:** crear/actualizar en la convención real (spec/ADR/FDD/README);
   ACs testeables; si no aporta valor/coste, declararlo.
5. **TDD:** rojo→verde con el framework del stack si existe; PBT/mutantes
   cuando el proyecto los soporte; evidencia real (comando + exit + pass rate).
6. **Docs:** actualizar la documentación real del proyecto; CHANGELOG,
   roadmap, MEJORAS o ADR solo si existen o son convención; commit convencional
   si el repo lo usa y cierre/CI/publish según corresponda.

## 5. Anti-patrones prohibidos

- Correr `ruff`/`vulture`/`pep649` en un repo Rust, Go o JS.
- Exigir `docs/specs/` o `CHANGELOG.md` a un proyecto que no los usa; usar su
  convención y documentar la decisión.
- Forzar una reescritura `O(n²)→O(n)` en una tarea CRUD, UI o configuración.
- Inventar URLs, resultados o verificación sin ejecutar/leer la fuente.
- Copiar rutas SWARMIND (`scripts/`, `Memory_Proyects/`) en proyectos ajenos
  sin comprobar que existen.
- Presentar como aplicada una técnica que no aplica al stack o al riesgo real.

## 6. Principios universales que siempre se conservan

- **RSF/FRS:** investigar y citar fuente antes de afirmar.
- **IDP:** auditar lo existente antes de reimplementar.
- **VER:** evidencia real (comandos, exit codes, tests) en vez de claims.
- **SMP/KISS/DRY:** solución mínima que cumple; lo no aplicable se documenta.
- **Honestidad:** separar lo implementado de lo no aplicado y su motivo.
- **Seguridad:** sin secretos ni rutas personales; validar inputs externos.
- **Documentación:** proyecto y decisiones actualizadas; Diátaxis/estilo del
  repo respetado.
