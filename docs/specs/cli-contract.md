# Spec — Contrato de CLI para agentes (cli-for-agent)

> Estado: **nueva** (2026-12-09, ciclo poteto).
> Dueño: `harness/quality/cli_contract.py` + `scripts/cli_audit.py`.
> Research: `docs/research/frontier-2026-12-09-poteto-methods.md`.

## 1. Objetivo

Auditar de forma determinista que los CLIs de `scripts/` son **manejables por
agentes**: no interactivos (o con escape), con `--help`/uso, salida legible por
máquina (`--json`), errores accionables, códigos de salida y `--dry-run` en lo
destructivo.

## 2. Problema

Un CLI que llama a `input()` deja al agente colgado; uno sin `--json` obliga a
parsear prosa; uno destructivo sin `--dry-run` impide probar. Es la práctica
`cli-for-agent` de Cursor/Lauren Tan y no había ninguna auditoría en el repo.

## 3. Diseño

```python
class Severity(str, Enum): ERROR, WARN
@dataclass(frozen=True)
class CliIssue: rule, severity, path, detail

def audit_text(path: str, text: str) -> list[CliIssue]
def audit_paths(paths) -> list[CliIssue]
def render(issues) -> str
def has_errors(issues) -> bool
```

Reglas:

| Regla | Severidad | Detección |
|---|---|---|
| `interactive` | ERROR | `input(`/`getpass` sin `--non-interactive`/`--yes` |
| `no-dry-run` | WARN | operación destructiva (`rmtree`, `.unlink(`, `git push`) sin `--dry-run` |
| `no-json` | WARN | sin `--json` |
| `no-usage` | WARN | sin `Uso:`/`Usage:` en el docstring |
| `no-exit` | WARN | sin `Exit:`/`exit code` |
| `no-actionable` | WARN | sin `WHAT:` ni `parser.error` |

CLI `scripts/cli_audit.py --paths scripts [--strict] [--json]`:
0 informativo, 1 con `--strict` y hallazgos, 2 rutas inválidas.

## 4. Criterios de aceptación

- **AC-CL1** — `input(` sin escape → ERROR `interactive`; con
  `--non-interactive` → sin ERROR.
- **AC-CL2** — `shutil.rmtree` sin `--dry-run` → WARN `no-dry-run`; con
  `--dry-run` → sin ese WARN.
- **AC-CL3** — Faltar `--json`, `Uso:`, `Exit:` o `WHAT:` añade los WARN
  correspondientes; un script limpio devuelve `[]`.
- **AC-CL4** — `audit_text` es determinista e idempotente (PBT); añadir
  `input(` añade exactamente un ERROR.
- **AC-CL5** — CLI: 0 informativo, 1 con `--strict` y hallazgos, 2 ruta
  inexistente; `--json` devuelve lista serializable.

## 5. Propiedades (PBT)

- **P1** — mismo texto → mismos issues (orden estable).
- **P2** — añadir una violación incrementa el conteo de esa regla en 1.

## 6. Complejidad

O(L) por archivo con regex lineales; O(F·L) en el directorio; sin dependencias.

## 7. No aplicado

- **Blocking en CI**: la deuda legacy (WARN) es alta; `--strict` queda para
  cuando se reduzca, igual que `review_rules`.
- **Segunda rúbrica de revisión (thermos)**: aplazada por coste de tokens sin
  caso medido.
