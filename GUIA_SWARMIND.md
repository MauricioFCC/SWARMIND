# Guía rápida de Swarmind

> Guía breve para el día a día. La documentación completa y canónica vive en
> [`docs/src/es/README.md`](docs/src/es/README.md); la instalación paso a paso,
> en [`SETUP.md`](SETUP.md).

## 1. Qué es

Swarmind es un **harness multi-agente en Python** para coordinar agentes de
código (OpenCode, Claude Code, Codex) con un solo motor modular:

- **Orquestación gobernada:** fan-out paralelo, votación y coordinación.
- **Routing de modelos:** small/frontier con fallback y economía de tokens.
- **Memoria portable:** RuscaDB local-first (por defecto), SQLite-vec y
  búsqueda federada.
- **Validación con evidencia:** TDD, PBT, mutación, gates y revisión ciega.

La diferencia no es el modelo: es el harness. Un agente sin proceso duplica
esfuerzo, no comparte memoria y no es medible.

## 2. Inicio rápido

```bash
git clone https://github.com/MauricioFCC/SWARMIND.git
cd SWARMIND

python scripts/install.py            # setup completo (Windows/Linux/macOS)
uv run python -m pytest harness/tests/ -q
python -m harness                    # menú interactivo
```

Delegación directa en lenguaje natural:

```bash
python harness/run.py "@builder: implementa una API REST con tests"
python harness/run.py "@scientist: investiga event-sourcing vs CQRS"
python harness/run.py "audita la seguridad de src/auth"
```

No hace falta añadir preámbulos de estilo o estándares: el harness ya los
inyecta. El detalle de delegación y ejemplos está en
[`docs/src/es/guide/como-usar.md`](docs/src/es/guide/como-usar.md).

## 3. Comandos diarios

### CLI `swarmind`

| Comando | Para qué |
|---|---|
| `python scripts/swarmind.py doctor` | Salud del entorno en un comando |
| `python scripts/swarmind.py plan "<tarea>"` | Playbook, agentes y pasos |
| `python scripts/swarmind.py map "<consulta>"` | Mapa de símbolos acotado por tokens |
| `python scripts/swarmind.py run -- <cmd>` | Ejecuta y comprime la salida |
| `python scripts/swarmind.py test --changed` | Solo tests afectados por `git status` |
| `python scripts/xtask.py check --skip tests` | Gates estáticos de calidad (20) |
| `python scripts/publish.py` | Push + sync global OpenCode + verificación |

### Comandos slash de OpenCode

`/frontera`, `/dispatch`, `/memoria`, `/map`, `/run`, `/mcp`, `/ver`, `/re`,
`/patch-free`. Cada uno conecta con un script o skill real del repo; la tabla
completa está en [`docs/src/es/guide/como-usar.md`](docs/src/es/guide/como-usar.md).

## 4. Agentes, skills y memoria

- **26 agentes** base en `.opencode/agents/` (coordinador, builder, scientist,
  guardian, evolve y especialistas de soporte).
- **50 skills** en `.opencode/skills/`, cada una con `SKILL.md`, `SKILL.min.md`
  y digest en `skills_registry.yaml`.
- **Memoria central** en `Memory_Proyects/data` con RuscaDB; se consulta y
  alimenta con `scripts/knowledge_catalog.py`.

```bash
python scripts/knowledge_catalog.py search "<tema>"
python scripts/knowledge_catalog.py feedback "<tema>" --ids <ids> --outcome useful --note "..."
python scripts/knowledge_catalog.py gaps
```

Índices generados: [`agents/INDEX.md`](docs/src/es/agents/INDEX.md) ·
[`skills/INDEX.md`](docs/src/es/skills/INDEX.md).

## 5. Flujo de trabajo recomendado

1. **Investigar primero** (RSF/FDS): leer código, docs y memoria antes de tocar.
2. **Especificar** si el cambio no es trivial: ACs testeables en `docs/specs/`.
3. **Implementar en vertical** con tests rojo → verde.
4. **Verificar con evidencia real** (`pytest`, `xtask`, `compileall`, docs).
5. **Cerrar**: actualizar `CHANGELOG.md`, roadmap y `.MEJORAS_SWARMIND.md`;
   commit convencional en español y `python scripts/publish.py`.

## 6. Calidad y propagación

- Gates: ruff, vulture, arquitectura + ratchet, complejidad, PEP 649, skills,
  docs-links, docs-index y `docs-consistency`.
- El pre-commit ejecuta QA rápido y la política `xtask`.
- `scripts/publish.py` propaga **solo** `.opencode/` al global
  (`~/.config/opencode`); los proyectos no guardan copias del cerebro.
- La suite local mide **8.8k+ tests**; el contrato vivo está en
  [`harness/README.md`](harness/README.md).

## 7. Mapa de documentación

| Si necesitas... | Empieza por |
|---|---|
| Aprender usando Swarmind | [`como-usar.md`](docs/src/es/guide/como-usar.md) |
| Instalar y configurar | [`SETUP.md`](SETUP.md) |
| Entender la arquitectura | [`swiss-watch.md`](docs/src/es/architecture/swiss-watch.md) |
| Ver agentes y skills | [`agentes-y-skills.md`](docs/src/es/guide/agentes-y-skills.md) |
| Estado y pendientes | [`roadmap/estado.md`](docs/src/es/roadmap/estado.md) |
| Cambios recientes | [`CHANGELOG.md`](CHANGELOG.md) |
| Contribuir | [`CONTRIBUTING.md`](CONTRIBUTING.md) |
| Seguridad | [`SECURITY.md`](SECURITY.md) |

## 8. Límites

- Los agentes usan tus permisos: no es un sandbox del sistema operativo.
- Salidas legales, médicas o de seguridad crítica requieren revisión humana.
- El sitio mdBook en inglés es un resumen; el español es la fuente primaria.
