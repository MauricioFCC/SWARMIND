<!-- GENERADO POR scripts/gen_docs_api.py — NO editar a mano. Regenerar con `python scripts/gen_docs_api.py`. -->

# API — `harness.federation.agent_card`

agent\_card — Identidad y descubrimiento de agentes por proyecto (ADR-0058).

## `AgentSkill`

Skill que un proyecto expone a otros agentes (formato A2A).

## `AgentCard`

Agent Card A2A de un proyecto del ecosistema.

### `has\_skill(skill\_id: str) -> bool`

Indica si la card declara una skill concreta.

### `to\_dict() -> dict[str, object]`

Serializa la card a dict compatible con agent-card.json.

### `card\_path(project\_root: Path) -> Path`

Retorna la ruta canónica de la card de un proyecto.

### `load\_agent\_card(project\_root: Path) -> AgentCard`

Carga y valida la Agent Card de un proyecto.

### `write\_agent\_card(card: AgentCard, project\_root: Path) -> Path`

Publica la card de un proyecto en su URI bien conocida.

### `discover\_cards(projects\_root: Path) -> list[AgentCard]`

Descubre las cards de todos los proyectos hermanos que publiquen una.
