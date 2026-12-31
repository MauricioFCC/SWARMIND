# Spec — Fachada CLI `swarmind` y paquete de contexto

> Estado: **nueva** (2026-12-09, ciclo CLI/tokens).
> Dueño: `scripts/swarmind.py` + `harness/quality/context_brief.py`.
> Research: `docs/research/frontier-2026-12-09-cli-tokens.md`.

## 1. Objetivo

Un solo punto de entrada con subcomandos ortogonales que delegan en las
utilidades existentes, más un paquete de contexto acotado que reduzca los
caracteres (tokens) que el agente debe leer para trabajar.

## 2. Problema

Siete scripts sueltos obligan a recordar ruta y flags; para decidir, el agente
suele leer spec y diff completos aunque solo necesite criterios, archivos
tocados y riesgos. Eso consume contexto y aumenta la latencia.

## 3. Diseño

### 3.1 `scripts/swarmind.py`

| Subcomando | Delega en | Uso |
|---|---|---|
| `plan "<tarea>"` | `playbooks.render_plan` | playbook + pasos + evidencia |
| `brief --spec S [--diff]` | `context_brief.build_brief` | contexto acotado (tokens) |
| `map [--root R] [--budget N] [--json]` | `context.repomap.build_repomap` | mapa de simbolos acotado (ciclo 11.125) |
| `run [--max-lines N] -- <cmd>` | `quality.shell_compress.compress_output` | comprime salida shell (ciclo 11.125) |
| `test --changed [targets...]` | `quality.test_selector.select_tests` | tests afectados por git status via AST (ciclo 11.126) |
| `evidence` | `feature_map` | evidencia de features |
| `audit` | `review_rules` + `cli_contract` | checks y contrato de CLI |
| `review --spec --diff` | `blind_review` | paquete de revisión ciega |
| `doctor` | `verify_swarmind_setup`, `wire_agents`, `canary` | salud en un comando |
| `test <target>` | `pytest` | resumen compacto + exit code |

Todos: sin prompts interactivos, `--json` donde aplica, exit 0/1/2.

### 3.2 `harness/quality/context_brief.py`

```python
@dataclass(frozen=True)
class FileStat: path, added, removed
@dataclass(frozen=True)
class Brief:
    title, criteria, files, risks, diff_excerpt
    input_chars, output_chars, saved_pct, truncated

def build_brief(spec_md, diff="", *, max_chars=4000) -> Brief
def render_brief(brief) -> str
```

- Criterios: reutiliza `extract_acceptance_criteria` (IDP), tope 12.
- Diffstat: cabeceras `+++ b/...`, cuenta `+`/`-` (excluye `+++`/`---`).
- Riesgos: tests tocados, rutas sensibles (`security`, `auth`, `secret`,
  `migration`), diff > 200 líneas.
- Truncado explícito con `[TRUNCADO: N]`; `saved_pct = 1 - output/input`.

## 4. Criterios de aceptación

- **AC-CB1** — `build_brief` extrae título y criterios AC de una spec; sin ACs
  devuelve `()`.
- **AC-CB2** — El diffstat cuenta añadidos/eliminados por archivo y lista los
  archivos tocados.
- **AC-CB3** — Riesgos detecta tests tocados, ruta sensible y diff grande.
- **AC-CB4** — `render_brief` respeta `max_chars`; si trunca, incluye
  `[TRUNCADO:`; `output_chars <= max_chars + len(marca)`.
- **AC-CB5** — `saved_pct` es correcto y el render no contiene fecha, host ni
  rutas personales.
- **AC-CB6** — `swarmind plan|brief|audit|doctor|test` enrutan y devuelven el
  exit esperado (0/1/2); `--json` es serializable.

## 5. Propiedades (PBT)

- **P1** — determinismo: mismo spec/diff → mismo `Brief`.
- **P2** — el brief nunca excede el presupuesto (con marca incluida).
- **P3** — añadir un archivo al diff incrementa `files` en 1.

## 6. Complejidad

`O(|spec| + |diff|)` tiempo; `O(max_chars)` memoria. Sin red ni dependencias.

## 7. No aplicado

- **Medir tokens reales de la sesión**: requiere telemetría del modelo; se mide
  el ahorro de caracteres de contexto.
- **Wizards interactivos**: bloquean agentes (cli-for-agent).
