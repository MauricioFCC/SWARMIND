<!-- GENERADO POR scripts/gen_docs_api.py — NO editar a mano. Regenerar con `python scripts/gen_docs_api.py`. -->

# API — `harness.orchestrator.ide_adapter`

IDEAdapter — Fachada de compatibilidad multi-harness.

## `IDESupport`

Describe el soporte de configuracion para un IDE especifico.

## `IDEAdapter`

Adaptador multi-harness — Fachada que delega en Multi-Harness Layer.

### `detect\_ides() -> list[str]`

Detecta que IDEs tienen configuracion presente en el proyecto.

**Retorna:** Lista con los nombres comerciales de los IDEs detectados.

### `export\_agents(target\_ide: str, dry\_run: bool = False) -> bool`

Exporta los agentes Swarmind al formato del IDE destino.

**Parámetros:**

- `target\_ide`: Nombre del IDE destino (debe estar en SUPPORTED\_IDES).
- `dry\_run`: Si es True, solo simula la operacion sin copiar.

**Retorna:** True si se exporto al menos un agente.

**Lanza:**

- `OSError`: Si hay errores de permisos al escribir en el destino.

### `export\_all(dry\_run: bool = False) -> dict[str, bool]`

Exporta la configuracion a todos los runtimes soportados.

**Parámetros:**

- `dry\_run`: Si es True, solo simula las operaciones.

**Retorna:** Dict con nombre de runtime -> resultado (True/False).

### `get\_supported\_ides() -> list[IDESupport]`

Retorna la lista completa de IDEs soportados.

**Retorna:** Copia de la lista SUPPORTED\_IDES con todos los IDEs.

### `detect\_runtime() -> RuntimeInfo`

Detecta el runtime activo actualmente.

**Retorna:** RuntimeInfo con la informacion del runtime detectado.

### `validate() -> bool`

Valida la estructura del proyecto para todos los runtimes.

**Retorna:** True si todo es valido.
