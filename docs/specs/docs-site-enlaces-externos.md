# Spec - Sitio mdBook, enlaces externos y cierre de históricos

> Estado: implementada (2026-12-23, ciclo 11.131).
> Dueño: `scripts/check_docs_links.py`, `scripts/build_docs_site.py`,
> `scripts/gen_docs_api.py`, `.github/workflows/docs.yml`,
> `.github/workflows/docs-external-links.yml`, `docs/src/es/roadmap/`.
> Relacionada: `docs-api-recursiva.md`.

## 1. Objetivo

Cerrar los pendientes documentales del ciclo 11.130: verificación de drift de
la API sin escritura, validación de enlaces externos en CI sin bloquear PR,
generación reproducible del sitio HTML en ES/EN y archivado legible del
histórico (roadmap, specs, research y referencias).

## 2. Diseño

- **API `--check`:** `gen_docs_api.py --check` compara los `.md` esperados
  contra disco (falta/desactualizado/obsoleto) sin escribir; exit 0 sin drift,
  1 con drift, 2 error. `--dry-run` valida el paquete sin mutar. Se ejecuta en
  el gate `docs-api` de `xtask`.
- **Enlaces externos:** `check_docs_links.py --external` extrae URLs http(s),
  deduplica sin fragmentos y verifica con HEAD→GET (fallback en 403/405/501),
  timeout y workers configurables; `fetcher` inyectable para tests sin red.
  Workflow `docs-external-links.yml` semanal + dispatch, independiente de PR.
- **Sitio HTML:** `build_docs_site.py` genera un `book.toml` temporal por
  idioma con `src`/`theme` relativos, ejecuta `mdbook build` para ES y EN en
  `docs/book/{es,en}` y escribe `docs/book/index.html`; soporta `--dry-run`,
  `--json`, `--mdbook-bin`. `docs.yml` instala mdBook 0.5.4 y usa el script.
- **Históricos:** `roadmap/estado.md` queda conciso (~100 líneas) y el
  registro completo se conserva en `roadmap/estado-historico.md`; se crean
  índices `docs/specs/README.md`, `docs/research/README.md` y
  `docs/src/es/reference/README.md` (nota de nombres legacy). El gate de
  enlaces cubre también `docs/specs/` y `docs/research/`.

## 3. Criterios de aceptación

- **AC-131-1:** `pytest harness/tests/test_docs_api.py` cubre `--check`,
  `--dry-run`, render Args/Returns/Raises y CLI; PBT sigue verde.
- **AC-131-2:** `pytest harness/tests/test_docs_external_links.py` valida
  extracción, 2xx/3xx vs 404/error y CLI con fetcher inyectado (cero red).
- **AC-131-3:** `pytest harness/tests/test_build_docs_site.py` valida config
  ES/EN, runner inyectable, dry-run, fallo y landing; build real local con
  mdBook 0.5.4 genera `docs/book/{es,en}/index.html` e `index.html`.
- **AC-131-4:** `python scripts/gen_docs_api.py --check` → exit 0; gate
  `docs-api` en `xtask`; `check_docs_links.py` interno → 0 rotos sobre docs
  públicos + specs + research.
- **AC-131-5:** `estado.md` ≤ 150 líneas y `estado-historico.md` conserva el
  registro; enlaces internos de specs/research pasan el checker.

## 4. Límites honestos

- La validación externa es semanal/no bloqueante para PR por flakiness de red;
  no garantiza disponibilidad de terceros.
- El sitio mdBook se construye localmente/CI; `docs/book/` no se versiona.
- El histórico no se reescribe; solo se archiva e indexa.
