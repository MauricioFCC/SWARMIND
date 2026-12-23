# Spec - Compresor de salida shell (`swarmind run`)

> Estado: implementada (2026-12-23, ciclo 11.125).
> Dueno: `harness/quality/shell_compress.py`, `scripts/swarmind.py`,
> `.opencode/commands/run.md`.
> Research: `docs/research/frontier-2026-12-23-tools-tokens.md`.

## 1. Objetivo

Reducir tokens consumidos por salidas de comandos de desarrollo antes de que el
agente las lea, con presupuesto explicito, invariante "nunca peor" y sin
dependencias externas (inspirado en RTK, sin instalar binario).

## 2. Diseno

- `CompressedOutput` (frozen dataclass): `text`, `raw_chars`, `out_chars`,
  `raw_lines`, `out_lines`, `saved_pct`, `estimated_tokens_before`,
  `estimated_tokens_after`, `truncated`, `kind`.
- `compress_output(text, *, max_lines=120, max_chars=12000,
  max_line_chars=240) -> CompressedOutput`: elimina ANSI, normaliza CRLF,
  recorta espacios finales, colapsa blancos, deduplica lineas exactas, recorta
  lineas largas (`...`), minifica JSON valido si es mas corto, y aplica
  presupuesto de lineas/chars con marca explicita
  `... [TRUNCADO: N ... omitid...] ...`.
- Invariante: si la salida comprimida no es estrictamente menor que la
  original, se devuelve la original (`kind="raw"`, `saved_pct=0`).
- CLI: `swarmind run [--max-lines N] [--max-chars N] [--json] -- <cmd...>`:
  ejecuta con argv (sin shell), imprime salida comprimida en stdout y resumen
  en stderr; `--json` emite `{exit, ms, output, stats}`; propaga exit code.
  Sin comando -> exit 2 con error explicito.
- Comando OpenCode `/run <comando>` documenta el wrapper.

## 3. Criterios de aceptacion

- **AC-SH1**: ANSI eliminado, duplicados colapsados, lineas largas recortadas,
  presupuesto de lineas/chars respetado con marca de truncado.
- **AC-SH2**: `out_chars <= raw_chars` para cualquier texto; si comprimir no
  reduce, `text == original`, `kind == "raw"`, `saved_pct == 0.0`.
- **AC-SH3**: `saved_pct == round(100*(1-out/raw), 1)` y
  `estimated_tokens_* == chars // 4`; salida determinista e idempotente.
- **AC-SH4**: CLI `swarmind run` propaga exit code, soporta `--json` y devuelve
  2 sin comando; `/run` existe y referencia `swarmind.py run`.
- **AC-SH5**: PBT sobre textos arbitrarios y casos borde (vacio, solo ANSI,
  JSON, muchas lineas).

## 4. Complejidad

`O(N)` tiempo sobre chars de salida; `O(max_chars)` memoria. Sin red.
