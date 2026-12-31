# Swarmind

![Swarmind](../../../assets/logo.svg)

**Harness en Python para coordinar agentes de codigo (OpenCode, Claude Code,
Codex) con un solo motor modular:** fan-out gobernado, routing de modelos,
memoria portable, economia de tokens y validacion que produce evidencia.

> Documentacion primaria en espanol. Para GitHub, el [README raiz](https://github.com/MauricioFCC/SWARMIND/blob/main/README.md)
> esta en ingles y el [hub de docs](https://github.com/MauricioFCC/SWARMIND/blob/main/docs/README.md) mapea las cuatro categorias
> de [Diataxis](https://diataxis.fr/).

## Estado en una vista

| | |
|---|---|
| Agentes | **26** subagentes especializados + coordinador |
| Skills | **50** con contrato, `SKILL.min.md` y digest |
| Comandos | **9** comandos slash en OpenCode + CLI `swarmind` |
| Tests | **8.8k+** en la suite local (TDD + PBT + mutacion) |
| Motor | Python 3.12+, hexagonal, paquetes por dominio |
| Memoria | **RuscaDB** local-first (default) + SQLite-vec + busqueda federada |
| Propagacion | solo `~/.config/opencode` (sin copias por proyecto) |

El detalle de estado, hitos y deuda esta en
[Estado del Proyecto](roadmap/estado.md).

## Empieza aqui

```bash
git clone https://github.com/MauricioFCC/SWARMIND.git
cd SWARMIND
python scripts/install.py      # Windows/Linux/macOS; sin PowerShell
uv run python -m pytest harness/tests/ -q
python -m harness              # menu interactivo
```

Delegacion directa:

```bash
python harness/run.py "@builder: implementa una API REST con tests"
python harness/run.py "investiga papers sobre transformers 2026"
```

Comandos de consola: `!health`, `!metrics`, `!skill list`, `!session`, `!reset`,
`!help`. Comandos slash de OpenCode: `/frontera`, `/dispatch`, `/memoria`,
`/map`, `/run`, `/mcp`, `/ver`, `/re`, `/patch-free`.

- Tutorial completo: [Como usar Swarmind](guide/como-usar.md)
- Instalacion paso a paso: [SETUP.md](../../../SETUP.md)
- Guia rapida en espanol: [GUIA_SWARMIND.md](../../../GUIA_SWARMIND.md)

## Mapa de documentacion

| Necesidad | Empieza por |
|---|---|
| **Tutorial** | [Como usar Swarmind](guide/como-usar.md) |
| **How-to** | [Instalacion](../../../SETUP.md) · [SSOT global](guide/opcion-a-ssot-global.md) · [Velocidad](guide/velocidad.md) |
| **Referencia** | [Agentes](agents/INDEX.md) · [Skills](skills/INDEX.md) · [API](api/) · [Specs](https://github.com/MauricioFCC/SWARMIND/tree/main/docs/specs) |
| **Explicacion** | [Arquitectura Swiss Watch](architecture/swiss-watch.md) · [Composicion](architecture/composicion.md) · [Filosofia](guide/filosofia.md) |
| **Estado** | [Roadmap](roadmap/estado.md) · [CHANGELOG](https://github.com/MauricioFCC/SWARMIND/blob/main/CHANGELOG.md) |

Documentacion relacionada en la raiz del repo:
[README](../en/README.md) · [SETUP](../../../SETUP.md) ·
[GUIA_SWARMIND](../../../GUIA_SWARMIND.md) ·
[CONTRIBUTING](../../../CONTRIBUTING.md) · [SECURITY](../../../SECURITY.md).

## Calidad y evidencia

- Gates locales: ruff, vulture, arquitectura + ratchet, complejidad N/2N/4N,
  ruff-ratchet, preview, PEP 649, skills y enlaces/indices de docs.
- `scripts/publish.py`: push + propagacion **solo** al global + verificacion de
  drift.
- Los indices de agentes/skills se generan desde `.opencode/`; no se editan a
  mano (`python scripts/gen_docs_index.py --write`).

## Limites

- No es un sandbox del sistema operativo: los agentes usan tus permisos.
- Salidas legales/medicas son borradores con revision humana obligatoria.
- El sitio mdBook en ingles es un resumen; el espanol es la fuente primaria.
