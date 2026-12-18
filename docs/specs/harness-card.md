# Spec — Harness Card versionado por run (SP-01)

> Estado: **implementada** (2026-12-18, ciclo evidencia del harness).
> Dueño: `harness/observability/harness_card.py` + `scripts/harness_card.py`.
> Research: `docs/research/frontier-2026-12-18-harness-evidence.md`.

## 1. Objetivo

Emitir un `HARNESS.json` por run que identifique el par modelo-harness: versión
del repo, componentes (8, en 3 bandas), digest de skills, límites de modelo,
servidores MCP y journal de mutaciones intra-run (prompt/skill/herramienta).

## 2. Problema

Sin disclosure no se puede comparar un resultado entre runs (arXiv:2605.23950,
2610.40917, 2605.12131): el harness cambia entre releases e incluso dentro de un
run si el agente edita sus skills o configuración.

## 3. Diseño

```python
@dataclass(frozen=True)
class Component: name: str; band: str; artifact: str
@dataclass(frozen=True)
class Mutation: target: str; before_sha: str; after_sha: str; at: str
@dataclass(frozen=True)
class HarnessCard:
    schema_version: int; card_id: str; repo_commit: str
    harness_version: str; model: str; components: tuple[Component, ...]
    skills_digest: str; limits: dict[str, int]; mcp_servers: tuple[str, ...]
    mutations: tuple[Mutation, ...]

def build_card(model, *, repo_commit="", harness_version="", limits=None,
               mcp_servers=(), root=None) -> HarnessCard
def add_mutation(card, target, before_sha, after_sha) -> HarnessCard
def compute_card_id(card) -> str        # sha256 del JSON canónico sin mutations
def verify_card(data: dict) -> list[str]
def write_card(card, path) -> Path
def load_card(path) -> HarnessCard
```

Componentes fijos (3 bandas):

| Banda | Componentes |
|---|---|
| cognitive | orchestration, context, tools, knowledge |
| control | sandbox, permissions |
| assurance | verification, runtime |

CLI `scripts/harness_card.py [--out F] [--model M] [--verify F]`; exit 0/1/2.

## 4. Criterios de aceptación

- **AC-HC1** — `build_card` produce 8 componentes, 3 bandas y un `card_id` de
  64 hex; mismas entradas → mismo `card_id` (determinista).
- **AC-HC2** — `skills_digest` es sha256 de los `SKILL.md` ordenados (cambia si
  cambia una skill).
- **AC-HC3** — `add_mutation` registra `target/before/after/at` sin cambiar el
  `card_id` (las mutaciones son journal, no identidad).
- **AC-HC4** — `verify_card` detecta schema incorrecto, componentes faltantes,
  banda desconocida y tipos inválidos.
- **AC-HC5** — `write_card`/`load_card` hacen round-trip JSON; `verify` del
  archivo devuelve `[]`; CLI `--verify` con archivo inválido → exit 1.
- **AC-HC6** — El card no contiene rutas personales ni secretos.

## 5. Propiedades (PBT)

- **P1** — determinismo de `card_id` para cualquier combinación de campos.
- **P2** — `verify_card(load_card(write_card(card))) == []` (round-trip).

## 6. Complejidad

O(1) por tarjeta + O(|skills|) para el digest; sin red ni dependencias.
