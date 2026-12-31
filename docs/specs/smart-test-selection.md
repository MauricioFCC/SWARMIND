# Spec - Seleccion incremental de tests (`swarmind test --changed`)

> Estado: implementada (2026-12-23, ciclo 11.126).
> Dueno: `harness/quality/test_selector.py`, `scripts/swarmind.py`.
> Research: `docs/research/frontier-2026-12-23-tools-tokens.md` (seccion 5).

## 1. Objetivo

Reducir el tiempo de feedback ejecutando solo los tests afectados por los
cambios locales, reutilizando el mapa AST `harness/quality/module_test_map.py`
(sin dependencia nueva; alternativa evaluada a `pytest-testmon`).

## 2. Diseno

- `select_tests(root, changed) -> list[str]`: normaliza rutas, usa
  `build_map(root)` y para cada archivo cambiado:
  - si es un test existente en `harness/tests/`, lo incluye;
  - si es un modulo del mapa, incluye `tests_directos` y `tests_por_import`.
  - devuelve lista ordenada; sin mapeo -> vacia.
- `parse_porcelain(output)`: extrae rutas de `git status --porcelain`
  (modified/untracked/renames/comillas).
- `swarmind test --changed`: consulta `git status --porcelain`, ejecuta solo
  los tests seleccionados; si hay `.py` de `harness/` sin mapeo hace fallback
  a los targets por defecto (nunca verde silencioso); si no hay cambios o no
  hay tests afectados, no ejecuta pytest y devuelve 0.

## 3. Criterios de aceptacion

- **AC-STS1**: `select_tests` devuelve test directo e import transitivo de un
  modulo; un test cambiado se selecciona a si mismo; un archivo sin mapeo
  devuelve vacio; rutas con `\` se normalizan.
- **AC-STS2**: `parse_porcelain` soporta modified, untracked, rename y comillas.
- **AC-STS3**: `swarmind test --changed` usa runner inyectable para git y
  pytest; fallback a targets si `harness/**.py` sin mapeo; sin cambios no
  invoca pytest y devuelve 0.
- **AC-STS4**: complejidad `O(M + T + tests seleccionados)` con el mapa AST
  existente; sin red; `--changed` no usa dependencias nuevas (el plugin
  `pytest-testmon` es opt-in para `--testmon`).
- **AC-STS5**: `swarmind test --testmon` es opt-in: si el plugin
  `pytest-testmon` no esta instalado devuelve exit 2 con hint de instalacion;
  si esta, pasa `--testmon` y fija `COVERAGE_CORE=ctrace` en el runner por
  defecto (cautela Python 3.14); `--testmon` y `--changed` son excluyentes.

## 4. Limites honestos

- La seleccion es por imports AST; imports dinamicos (`importlib`, plugins)
  pueden requerir ejecutar targets explicitos.
- Modulos centrales (`mcp_catalog`, `common`) pueden mapear cientos de tests;
  el beneficio es mayor en modulos de hoja.
