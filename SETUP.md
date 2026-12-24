# Instalación y configuración de Swarmind

> Guía operativa paso a paso. Para una visión rápida del uso diario, consulta
> [`GUIA_SWARMIND.md`](GUIA_SWARMIND.md); para el mapa completo de docs,
> [`docs/README.md`](docs/README.md).

## 1. Requisitos

- **Python 3.12+** (el proyecto se desarrolla y prueba en 3.14).
- **uv** (recomendado) o `pip`.
- **Git**.
- Opcional: OpenCode, Claude Code o Codex para usar Swarmind como cerebro de
  agentes; GPU NVIDIA para `scripts/enable_gpu.py`.

```powershell
# Windows (ejemplo)
winget install astral-sh.uv
winget install Git.Git
```

## 2. Instalación en un comando

```bash
git clone https://github.com/MauricioFCC/SWARMIND.git
cd SWARMIND
python scripts/install.py          # Windows, Linux y macOS
# ./scripts/install.sh             # alternativa POSIX
```

`scripts/install.py` verifica Python, instala `uv` si falta, sincroniza las
dependencias del proyecto, instala los git hooks, propaga `.opencode/` al
global de OpenCode y comprueba el import del harness. Para simular sin escribir
nada:

```bash
python scripts/install.py --dry-run
```

## 3. Instalación manual

```bash
uv sync --extra dev
cp .env.example .env               # edita tus claves locales; .env no se versiona
uv run python scripts/setup_memory_central.py   # memoria central en RuscaDB
uv run python scripts/sync_opencode_global.py   # cerebro + config al global
uv run python scripts/validate_skills.py --strict
python -c "import harness; print('Harness OK')"
```

Sin `uv`, también existe el camino mínimo con `pip`:

```bash
python -m venv .venv
# Windows: .venv\Scripts\activate    POSIX: source .venv/bin/activate
pip install -e ".[dev]"
```

## 4. Memoria central (RuscaDB)

El runtime usa **RuscaDB** como backend persistente local-first (vectores, FTS
y grafo). La memoria de conocimiento entre proyectos vive en
`Memory_Proyects/data` y se alimenta con el catálogo:

```bash
python scripts/knowledge_catalog.py search "<tema>"
python scripts/knowledge_catalog.py feedback "<tema>" --ids <ids> --outcome useful --note "..."
python scripts/knowledge_catalog.py gaps
```

Variables útiles (ver `.env.example`): `SWARMIND_MEMORY_ROOT`,
`DEV_SPACE_ROOT`, `OPENCODE_GLOBAL_DIR`, `VECTOR_BACKEND`. Ninguna ruta
personal está hardcodeada: usa `Path.home()` o variables de entorno.

## 5. Propagación global (Opción A)

Swarmind es la fuente única de verdad (`.opencode/`). `scripts/publish.py` y
`scripts/sync_opencode_global.py` propagan **solo** al global de OpenCode
(`~/.config/opencode`): agentes, skills, core, comandos, `AGENTS.md`, MCP y la
estructura de memoria. Los proyectos no guardan copias del cerebro.

```bash
python scripts/sync_opencode_global.py            # sincroniza al global
python scripts/verify_global_sync.py              # verifica que no hay drift
python scripts/publish.py                         # push + sync + verificación
```

El detalle de sincronización y despliegue a proyectos está en
[`docs/src/es/guide/opcion-a-ssot-global.md`](docs/src/es/guide/opcion-a-ssot-global.md).

## 6. Verificación de la instalación

```bash
uv run python -m pytest harness/tests/ -q
python scripts/xtask.py check --skip tests
python scripts/swarmind.py doctor
python scripts/validate_skills.py --strict
```

- `pytest harness/tests` ejecuta la suite local (~8.8k tests).
- `xtask check --skip tests` ejecuta los 21 gates estáticos.
- `swarmind doctor` resume salud de entorno, wiring y canary.

## 7. Comandos frecuentes

| Comando | Uso |
|---|---|
| `python scripts/swarmind.py plan "<tarea>"` | Playbook + pasos sugeridos |
| `python scripts/swarmind.py map "<consulta>"` | Mapa de símbolos acotado por tokens |
| `python scripts/swarmind.py run -- <cmd>` | Ejecuta y comprime la salida |
| `python scripts/swarmind.py test --changed` | Solo tests afectados por cambios locales |
| `python scripts/publish.py` | Publica y propaga el cerebro global |

## 8. Solución de problemas

| Síntoma | Causa probable | Acción |
|---|---|---|
| `ModuleNotFoundError: harness` | Entorno fuera del repo o sin instalar | Ejecuta desde la raíz con `.venv` activo o `uv run` |
| Tests fallan por binario nativo | Falta la DLL/so de RuscaDB | `python scripts/install.py` o compila `ruscadb-ffi` |
| Cambios no aparecen en OpenCode | Global desactualizado | `python scripts/sync_opencode_global.py` |
| Gate de docs en rojo | Enlaces o índices desactualizados | `python scripts/gen_docs_index.py --write` y `python scripts/check_docs_links.py` |
| Pre-commit bloquea el commit | Política de calidad en rojo | Ejecuta `python scripts/xtask.py check --skip tests` y corrige |

## 9. Siguientes pasos

- Uso diario y comandos slash: [`docs/src/es/guide/como-usar.md`](docs/src/es/guide/como-usar.md).
- Agentes y skills: [`docs/src/es/guide/agentes-y-skills.md`](docs/src/es/guide/agentes-y-skills.md).
- Contribuir: [`CONTRIBUTING.md`](CONTRIBUTING.md).
- Seguridad: [`SECURITY.md`](SECURITY.md).
- Estado y pendientes: [`docs/src/es/roadmap/estado.md`](docs/src/es/roadmap/estado.md).
