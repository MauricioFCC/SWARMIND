# Spec - Comandos OpenCode, contexto, memoria global y tests aplicables

> Estado: implementada (2026-12-23, ciclo 11.124).
> Dueno: `.opencode/commands/`, `.opencode/README.md`, `docs/src/es/guide/`,
> `harness/tests/test_opencode_commands_contract.py`.
> Research: `docs/research/frontier-2026-12-23-opencode-commands.md`.
> Principios: `SPE`, `IDP`, `CLR`, `ORT`, `STD`, `AUT`, `TST`, `GATE`, `MEM`.

## 1. Objetivo

Optimizar los comandos personalizados de OpenCode (`.opencode/commands/`),
corregir documentacion desactualizada, cerrar el ciclo de memoria global
(`/memoria`) y endurecer tests de recursion y de principios Go aplicables,
con contrato ejecutable y sin duplicar doctrina.

## 2. Problema

- `$MODEL` no es placeholder valido de OpenCode; `/mcp` citaba
  `experimental.mcp_timeout` (V1) en vez de `mcp.timeout.*`.
- Faltaba `/memoria` para el ciclo search -> feedback -> gaps de
  `scripts/knowledge_catalog.py`.
- `.opencode/README.md` y guias declaraban 5/10/35/49 agentes/skills, 394
  tests, LanceDB y V1; `frontier-cycle.md` citaba `fail_under=62` y 44 skills.
- `test_bounded_recursion.py` no tenia PBT; no habia prueba Go (CLR/ORT/STD/AUT)
  sobre comandos.

## 3. Criterios de aceptacion

- **AC-CMD1**: todo `.opencode/commands/*.md` tiene frontmatter YAML valido con
  solo campos oficiales (`description`, `agent`, `model`, `subagent`,
  `subtask`), `description` no vacia <=160 chars, `agent` (si existe) apunta a
  un agente base real, y el cuerpo contiene `$ARGUMENTS`.
- **AC-CMD2**: no aparece ningun placeholder no soportado (`$MODEL` y similares)
  y todos los paths explicitos `scripts/`, `harness/`, `docs/`, `.opencode/`
  (sin `<...>` ni sufijos incompletos) existen.
- **AC-CMD3**: existen y son exigidos por tests los 7 comandos: `dispatch`,
  `frontera`, `memoria`, `mcp`, `patch-free`, `re`, `ver`; cada comando
  <=1600 chars; descripciones y cuerpos unicos (ortogonalidad).
- **AC-CMD4**: `/memoria` documenta search, feedback (`useful|stale|missing`) y
  gaps de `scripts/knowledge_catalog.py`; `/patch-free` no usa `$MODEL`;
  `/mcp` usa `mcp.timeout` y 90000 ms; `/frontera` cita `scripts/plan.py`,
  memoria y `scripts/publish.py`; `/dispatch` cita `scripts/plan.py` y
  `feature_check.py`; `/ver` cita `feature_check.py`.
- **AC-DOC1**: `.opencode/README.md` declara 26 agentes, 50 skills, los 7
  comandos y `RuscaDB`; guias declaran 50 skills/26 agentes; `frontier-cycle.md`
  cita `fail_under = 80` y 50 skills; `recursive-harness-optimization.md`
  declara estado parcial implementado (bounded + reflection; DSPy no aplicado).
- **AC-GO1**: el contrato de comandos prueba CLR (descripcion <=160 y cuerpo
  terso), ORT (descripciones/cuerpos unicos), STD (paths existentes, sin
  dependencias nuevas) y AUT (contrato deterministico ejecutado en pytest).
- **AC-REC1**: PBT con Hypothesis sobre `BoundedRecursion`: `depth_used <=
  max_depth`, `len(history) <= max_depth`, `tokens_used <= max_tokens + 100`,
  early-stop <= `patience + 1`, `record` no acepta negativos, `max_depth=0`
  no itera.
- **AC-MEM1**: se ejecuta `knowledge_catalog.py search` + `feedback` con ids
  reales y se reporta `gaps`; `/memoria` es el punto de entrada documentado.

## 4. Diseno

- Nuevo comando `.opencode/commands/memoria.md` (~11 lineas, `$ARGUMENTS`).
- Ajustes minimos en `frontera.md`, `dispatch.md`, `ver.md`, `mcp.md`,
  `patch-free.md` (sin new agent/skill; IDP).
- Nuevo test `harness/tests/test_opencode_commands_contract.py` (<=500LC,
  funciones <=30LC, solo stdlib + PyYAML).
- PBT en `harness/tests/test_bounded_recursion.py` (40 ejemplos por property).
- Docs: `.opencode/README.md` reescrito; `como-usar.md`, `agentes-y-skills.md`,
  `README.md`, specs `frontier-cycle.md`, `recursive-harness-optimization.md`.
- `.opencode/config/project_config.yaml`: `skill_count` 42 -> 50.

## 5. Complejidad

- Tests de contrato: O(comandos + caracteres) ~ms; sin red.
- PBT recursion: O(max_examples * max_depth) con max_depth<=8; <1 s.
- Contexto: `/memoria` solo se carga al invocarse; comandos agregados < 5.5 KB.
- Sin cambios en runtime de produccion del harness (solo tests/docs/comandos).

## 6. Evidencia exigida

```bash
pytest harness/tests/test_opencode_commands_contract.py \
  harness/tests/test_opencode_runtime_contract.py \
  harness/tests/test_frontier_cycle_contract.py \
  harness/tests/test_bounded_recursion.py \
  harness/tests/test_recursive_harness.py \
  harness/tests/test_principles_go.py -q
python scripts/validate_skills.py --strict
python scripts/check_docs_consistency.py
python scripts/xtask.py check --skip tests
```

## 7. No aplicado (honesto)

- No se crea skill nueva ni comando `/go` (duplicaria `base_principles` N1).
- No se añade parser de templates de OpenCode fuera de los invariantes
  verificables en repo (shell blocks no se ejecutan en tests).
- `/memoria` no escribe en el store global desde el contrato: el feedback lo
  ejecuta el agente al usar una entrada (regla MEM).
