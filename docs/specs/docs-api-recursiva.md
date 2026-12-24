# Spec - API recursiva y barrido CRUD de documentacion

> Estado: implementada (2026-12-23, ciclo 11.130).
> Dueno: `scripts/gen_docs_api.py`, `scripts/check_docs_links.py`,
> `docs/src/es/api/`, `docs/src/es/technical/`, `docs/src/es/{agents,skills}/`.
> Research: `docs/research/frontier-2026-12-23-auditoria-docs-api.md`.
> Relacionada: `docs/specs/docs-ssot-drift.md`, `docs/specs/repo-image-docs-2026-11-06.md`.

## 1. Objetivo

Eliminar los enlaces rotos y la documentacion duplicada/obsoleta del arbol
publico, generando la referencia API de forma recursiva y aplicando CRUD
documental con gates deterministas.

## 2. Diseno e interfaces

- `scripts/gen_docs_api.py`:
  - `_is_public_module(name, member) -> bool`: modulo Griffe, no privado, no
    `tests`.
  - `_iter_submodules(module, prefix) -> list[tuple[str, Module]]`: recorrido
    recursivo en profundidad de submodulos publicos.
  - `_write_submodule_docs(output, modules) -> set[Path]`: escribe un `.md` por
    modulo y devuelve rutas resueltas.
  - `_cleanup_stale_docs(output, prefix, expected)`: borra `.md` con cabecera
    `_HEADER` que ya no existen en el codigo.
  - `_resolve_package(top, package) -> Module`: acepta `harness`, `a/b` o
    `a.b`.
  - `generate(package, output, *, dry_run=False) -> Path`: carga
    `_HARNESS_ROOT` explicito con Griffe, genera submodulos e indice, limpia
    obsoletos y devuelve el indice; `dry_run=True` valida sin escribir.
  - CLI `--dry-run` para simular sin mutar el arbol; errores de lectura en
    limpieza se registran con `logger.warning` (sin `except` silencioso).
- `scripts/check_docs_links.py`: `default_paths()` incluye docs raiz + todos
  los `.md` de `docs/src/`, `docs/knowledge/`, `docs/skills/` y `docs/fdd/`.
- CRUD documental:
  - **Create/Update:** docs API generadas para todos los submodulos publicos;
    `technical/manual-tecnico.md` reescrito conciso; `technical/INDEX.md`,
    `skills/otras.md` (50 skills) y guias alineadas.
  - **Delete:** paginas individuales duplicadas `docs/src/es/agents/*.md`
    (salvo `INDEX.md`), `docs/src/es/skills/*.md` (salvo `INDEX.md`,
    `registry.md`, `tiers.md`, `otras.md`) y stubs `technical/*.md` (salvo
    `INDEX.md` y `manual-tecnico.md`).

## 3. Criterios de aceptacion

- **AC-API1**: `generate()` escribe docs para submodulos anidados publicos,
  omite privados/`tests`, limpia `.md` generados obsoletos y todos los enlaces
  generados resuelven (`harness/tests/test_docs_api.py` + PBT).
- **AC-API2**: `python scripts/gen_docs_api.py` regenera `docs/src/es/api/`;
  `python scripts/check_docs_links.py` reporta **0 enlaces rotos** sobre todos
  los docs publicos (incluidos `docs/src/es/api/`, guias, reference y technical).
- **AC-API3**: no quedan paginas duplicadas de agentes/skills ni stubs tecnicos
  con rutas muertas; `docs/src/es/agents/INDEX.md`, `skills/INDEX.md`,
  `registry.md` y `tiers.md` siguen siendo la referencia canonica.
- **AC-API4**: `pytest harness/tests/test_docs_api.py
  harness/tests/test_docs_image.py harness/tests/test_docs_consistency.py -q`
  verde; gates `xtask` (ruff, preview, arquitectura, complejidad, PEP 649,
  vulture, docs) en verde.
- **AC-API5**: complejidad de generacion O(M) en modulos publicos (antes O(T)
  con T de primer nivel); sin dependencias nuevas.

## 4. Limites

- `roadmap/estado.md`, `docs/specs/` y `docs/research/` se conservan como
  registro historico; no se reescriben.
- Los enlaces externos no se validan en el gate local (solo internos).
