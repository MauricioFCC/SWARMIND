# Spec - CLI `swarmind map` (RepoMap con presupuesto)

> Estado: implementada (2026-12-23, ciclo 11.125).
> Dueno: `scripts/swarmind.py`, `harness/context/repomap.py`,
> `.opencode/commands/map.md`.
> Research: `docs/research/frontier-2026-12-23-tools-tokens.md`.

## 1. Objetivo

Exponer el RepoMap existente (`harness.context.repomap.build_repomap`) como
herramienta CLI y comando OpenCode para dar contexto de simbolos rankeado y
acotado por tokens sin leer archivos completos (IDP: no se reimplementa el mapa).

## 2. Diseno

- `swarmind map [--root R] [--budget N] [--include-tests] [--json]`:
  llama `build_repomap(root, budget_tokens=budget, include_tests=...)`.
- Salida humana: `map.text` + linea resumen
  `# repomap files=F symbols=S kept=K tokens=T`.
- `--json`: `{"text": ..., "stats": {"files": F, "symbols": S, "kept": K,
  "tokens": T}}`.
- Root inexistente -> exit 2 con error accionable.
- Comando `/map [consulta]` referencia `scripts/swarmind.py map` y budget.

## 3. Criterios de aceptacion

- **AC-MAP1**: `swarmind map` sobre repo fixture devuelve mapa deterministico,
  respeta `--budget` (tokens <= presupuesto + tolerancia de render) y excluye
  tests por defecto; `--include-tests` los incluye.
- **AC-MAP2**: `--json` expone `text` y `stats` con las 4 claves; salida humana
  muestra el resumen.
- **AC-MAP3**: root invalido -> exit 2; `/map` existe, es terso y cita
  `swarmind.py map`.

## 4. Complejidad

Igual que `build_repomap`: `O(total_chars + total_tokens + S log S)` tiempo y
`O(output)` memoria; la CLI anade `O(output)` de serializacion.
