<!-- GENERADO POR scripts/gen_docs_api.py — NO editar a mano. Regenerar con `python scripts/gen_docs_api.py`. -->

# API — `harness.delegate`

logger = logging.getLogger(\_\_name\_\_)

### `resolve\_role(role\_alias: str) -> str \| None`

Resuelve un alias a su nombre canónico de agente.

**Parámetros:**

- `role\_alias`: Alias (@pm, @swe) o nombre parcial

**Retorna:** Nombre canónico o None si no se encuentra.

### `delegate\_task(task\_text: str, extra\_args: list[str] \| None = None) -> int`

Parsea la tarea, detecta rol si es necesario, y delega a run.py.

**Parámetros:**

- `task\_text`: Texto de la tarea (puede incluir @rol: prefix).
- `extra\_args`: Flags adicionales para run.py.

**Retorna:** Código de salida del subprocess.

### `main() -> int`

Delegate main entry point.
