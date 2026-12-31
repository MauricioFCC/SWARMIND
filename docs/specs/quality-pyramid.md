# Spec — Calidad a velocidad de agente: correcciones → checks y evidencia de features

> Estado: **nueva** (2026-12-08, ciclo frontera *All Code Is Slop*).
> Dueño: `harness/quality/` + `scripts/`.
> Research: `docs/research/frontier-2026-12-08-slop-quality.md`.

## 1. Objetivo

Bajar dos capas de la «pirámide inversa de confianza» al código:

1. **Correcciones recurrentes → checks deterministas** con un diagnóstico que
   el agente lee en el punto de violación (no en prosa que envejece).
2. **Mapa de features ejecutable** con un driver que produce evidencia
   estructurada (exit code, hash de stdout, duración) en lugar de afirmaciones.

## 2. Problema

- Las correcciones de review viven en `AGENTS.md`, skills y ADRs: prosa que el
  agente olvida y que no bloquea nada. Un mismo error puede repetirse N veces.
- No hay una forma canónica de «ejercitar la feature X» y demostrar que
  funciona: cada agente inventa el comando y reporta en prosa.
- Prohibir comentarios sin más criterio es subjetivo; hace falta un umbral
  determinista para el rationale que debería vivir en docstring/spec.

## 3. Diseño

### 3.1 `harness/quality/review_rules.py`

```python
class EnforcementLayer(str, Enum):
    API = "api"; STATIC = "static"; TYPE_TEST = "type_test"
    RUNTIME = "runtime"; PROSE = "prose"

@dataclass(frozen=True)
class ReviewRule:
    id: str; symptom: str; layer: EnforcementLayer
    pattern: re.Pattern[str]; message: str  # WHAT/WHY/WHERE/FIX

@dataclass(frozen=True)
class Finding:
    rule_id: str; path: str; line: int; message: str

DEFAULT_RULES: tuple[ReviewRule, ...]  # RR001..RR006
```

Reglas (deterministas, sin AST):

| ID | Síntoma (comentario recurrente) | Detección |
|---|---|---|
| RR001 | «este except se traga el error» | `except ...:` seguido de `pass` |
| RR002 | «no uses print en el harness» | `print(` en `harness/` (fuera de tests) |
| RR003 | «no toques sys.path» | `sys.path.insert/append` fuera de scripts/tests |
| RR004 | «TODO sin dueño ni issue» | `TODO`/`FIXME` sin `#123` ni `(owner)` |
| RR005 | «mutable default argument» | `def f(..., x=[]/{} )` |
| RR006 | «rationale en comentario, no en docstring/spec» | bloque de >3 líneas `#` consecutivas |

`scan_text(path, text)` y `scan_paths(roots)` devuelven `Finding`s en orden
estable. `render_findings()` imprime `path:line [RRxxx] mensaje`.

### 3.2 `harness/quality/feature_map.py`

```python
@dataclass(frozen=True)
class Feature:
    id: str; description: str; command: tuple[str, ...]
    expected_exit: int = 0

@dataclass(frozen=True)
class EvidenceBundle:
    feature_id: str; command: tuple[str, ...]; exit_code: int
    ok: bool; stdout_sha256: str; duration_ms: int

run_feature(feature, runner=subprocess_runner) -> EvidenceBundle
render_evidence(bundles) -> str  # markdown sin fecha/host
```

`load_feature_map(path)` valida el JSON (id único, comando no vacío). Mapa por
defecto con features de solo lectura de SWARMIND (verify setup, self-update
check, gates de docs, help de blind review).

### 3.3 CLIs

- `scripts/review_rules.py --paths harness scripts [--json] [--diff]`.
- `scripts/feature_check.py [--feature ID] [--map PATH] [--out DIR]`.

Exit: 0 = limpio/ok, 1 = hallazgos/evidencia fallida, 2 = uso inválido.

## 4. Criterios de aceptación

- **AC-QP1** — Cada regla por defecto detecta su síntoma en un fixture y su
  mensaje contiene `WHAT:`, `WHY:`, `WHERE:` y `FIX:`.
- **AC-QP2** — Código limpio produce cero hallazgos (sin falsos positivos en
  el propio módulo y en un fixture sano).
- **AC-QP3** — `scan_text` es determinista e idempotente: mismo texto → mismos
  hallazgos, en el mismo orden (PBT).
- **AC-QP4** — El escaneo es O(L·R): una entrada de 10 000 líneas con 6 reglas
  termina en < 2 s (medido).
- **AC-QP5** — `review_rules.py` devuelve exit 1 con hallazgos, 0 limpio y 2
  con `--json` + ruta inexistente.
- **AC-QP6** — `load_feature_map` rechaza JSON inválido, ids duplicados y
  comandos vacíos con `ValueError` WHAT/WHY/WHERE.
- **AC-QP7** — `run_feature` captura exit distinto del esperado como
  `ok=False` sin lanzar; `--feature` desconocida → exit 2.
- **AC-QP8** — `render_evidence` es determinista y no contiene fecha, hora ni
  nombre de host (apto para paquete de revisión ciega).

## 5. Propiedades (PBT)

- **P1** — `scan_text` es puro: dos llamadas con el mismo texto devuelven la
  misma lista.
- **P2** — Añadir una línea que viola una regla incrementa el número de
  hallazgos de esa regla en exactamente 1.
- **P3** — `render_evidence(bundles)` no depende del orden de inserción para
  el mismo conjunto (se ordena por `feature_id`).

## 6. Complejidad

- `scan_text`: `O(L·R)` con R=6 (constante) → `O(L)`; memoria `O(H)`.
- `run_feature`: `O(1)` + coste del comando (fuera de nuestro control).
- Sin dependencias nuevas; sin red.

## 7. Integración

- `feature_check` se puede usar antes de pedir revisión: el paquete de
  revisión ciega adjunta la evidencia.
- `review_rules --diff` está pensado para `git diff | ...` en pre-commit; no se
  activa como gate global para no bloquear por deuda legacy (se mide y se
  decide con evidencia). El hook de pre-commit es local (generado y gitignored);
  el CLI es la superficie portable.

## 8. No aplicado (honesto)

- **Ban total de comentarios**: subjetivo; se sustituye por el umbral
  determinista de RR006.
- **TLA+/Lean**: sin flujos distribuidos ni algoritmos que lo justifiquen hoy.
- **Scorecard PRs/reverts**: requiere historial de reversiones fiable.
- **Driver de UI con screenshots**: SWARMIND es un harness CLI, no una app
  Electron; la evidencia es exit/stdout/hash.

## 9. Anexo — integración de pstack (2026-12-08)

pstack (Lauren Tan) aporta dos mecanismos que SWARMIND no tenía: un **router
por intención** (`/poteto-mode` + 22 playbooks) y **24 principios con nombre**
que se citan junto a la decisión que cambiaron. No se copian las 60 skills
(IDP): se codifican como datos + funciones puras y se mapean a los códigos N1
existentes.

### 9.1 `harness/quality/playbooks.py`

```python
@dataclass(frozen=True)
class Playbook:
    id: str; stage: str; triggers: tuple[str, ...]
    steps: tuple[str, ...]; evidence: tuple[str, ...]
    principles: tuple[str, ...]

select_playbook(task: str) -> Playbook   # determinista, default = feature
render_plan(task: str, playbook: Playbook) -> str  # goal + pasos + evidencia
```

7 playbooks (no 22): investigation, bug-fix, perf, feature, refactor,
prototype, shipping. Cada uno declara la **evidencia** exigida (el «prove it
works» de pstack) y los principios que lo gobiernan.

### 9.2 `harness/quality/principles.py`

```python
@dataclass(frozen=True)
class Principle:
    name: str; stage: str; rule: str; codes: tuple[str, ...]

PSTACK_PRINCIPLES: tuple[Principle, ...]  # 24
unmapped_principles() -> tuple[str, ...]  # debe ser ()
principles_for(code: str) -> tuple[Principle, ...]
render_table() -> str
```

Cada principio referencia ≥1 código N1; un test verifica que los 24 están
mapeados y que ningún código citado falta del N1 (trazabilidad sin duplicar
doctrina).

### 9.3 Criterios de aceptación del anexo

- **AC-QP9** — Los 24 principios pstack están mapeados a ≥1 código N1
  existente; `unmapped_principles()` devuelve `()`.
- **AC-QP10** — `select_playbook` es determinista: para cada intención conocida
  devuelve su playbook; una tarea sin señal devuelve `feature`.
- **AC-QP11** — `render_plan` incluye el goal reafirmado, los pasos, la
  evidencia exigida y los principios; no contiene fechas ni rutas personales.
- **AC-QP12** — `scripts/plan.py "<tarea>"` imprime el plan y devuelve 0;
  `--json` devuelve `playbook`, `steps`, `evidence`, `principles`.

### 9.4 Propiedades

- **P4** — `select_playbook` es puro: mismo texto → mismo playbook.
- **P5** — Todo playbook cita ≥1 principio existente en `PSTACK_PRINCIPLES`.

