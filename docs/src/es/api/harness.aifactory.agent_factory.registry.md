<!-- GENERADO POR scripts/gen_docs_api.py — NO editar a mano. Regenerar con `python scripts/gen_docs_api.py`. -->

# API — `harness.aifactory.agent_factory.registry`

Catalogo YAML de plantillas del On-Demand Agent Factory.

## `AgentTemplateRegistry`

Catalogo de plantillas de agentes cargado desde un archivo YAML.

### `templates() -> tuple[AgentTemplate, ...]`

Retorna las plantillas en orden de registro.

### `get(template\_id: str) -> AgentTemplate \| None`

Busca una plantilla por su identificador.

### `domains() -> frozenset[str]`

Retorna la union de todos los domain\_tags del catalogo.
