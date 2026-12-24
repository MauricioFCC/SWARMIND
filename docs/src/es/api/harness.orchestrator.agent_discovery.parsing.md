<!-- GENERADO POR scripts/gen_docs_api.py — NO editar a mano. Regenerar con `python scripts/gen_docs_api.py`. -->

# API — `harness.orchestrator.agent_discovery.parsing`

Agent Discovery parsing — frontmatter YAML e inferencia de perfiles.

### `parse\_agent\_profile(md\_file: Path) -> dict[str, Any] \| None`

Parsea un archivo .md de agente y extrae su perfil.

**Parámetros:**

- `md\_file`: Ruta al archivo .md del agente

**Retorna:** Dict con name, domain, triggers, capabilities, aliases, description

**Retorna:** o None si el archivo no es un perfil valido.
