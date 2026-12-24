<!-- GENERADO POR scripts/gen_docs_api.py — NO editar a mano. Regenerar con `python scripts/gen_docs_api.py`. -->

# API — `harness.federation.agent_card`

agent\_card — Identidad y descubrimiento de agentes por proyecto (ADR-0058).

## `AgentSkill`

Skill que un proyecto expone a otros agentes (formato A2A).

## `AgentCard`

Agent Card A2A de un proyecto del ecosistema.

### `has\_skill(skill\_id: str) -> bool`

Indica si la card declara una skill concreta.

**Parámetros:**

- `skill\_id`: Identificador de la skill buscada.

**Retorna:** True si la skill está declarada.

### `to\_dict() -> dict[str, object]`

Serializa la card a dict compatible con agent-card.json.

**Retorna:** Dict con todos los campos del contrato.

### `card\_path(project\_root: Path) -> Path`

Retorna la ruta canónica de la card de un proyecto.

**Parámetros:**

- `project\_root`: Raíz del proyecto.

**Retorna:** Ruta a .opencode/.well-known/agent-card.json.

### `load\_agent\_card(project\_root: Path) -> AgentCard`

Carga y valida la Agent Card de un proyecto.

**Parámetros:**

- `project\_root`: Raíz del proyecto.

**Retorna:** AgentCard validada.

**Lanza:**

- `FileNotFoundError`: si el proyecto no publica card
(WHAT no existe / WHY sin card no hay descubrimiento /
WHERE ruta well-known).
- `ValueError`: si la card viola el contrato (delegado a \_parse\_card)
o el JSON es inválido.

### `write\_agent\_card(card: AgentCard, project\_root: Path) -> Path`

Publica la card de un proyecto en su URI bien conocida.

**Parámetros:**

- `card`: Card a publicar.
- `project\_root`: Raíz del proyecto destino.

**Retorna:** Ruta del archivo escrito.

**Lanza:**

- `OSError`: propagada si no se puede escribir (sin except silencioso).

### `discover\_cards(projects\_root: Path) -> list[AgentCard]`

Descubre las cards de todos los proyectos hermanos que publiquen una.

**Parámetros:**

- `projects\_root`: Directorio raiz que contiene los proyectos
hermanos. Los proyectos sin card se ignoran silenciosamente
(no publican = no participan; decisión explícita, no error).

**Retorna:** Lista de cards ordenadas por nombre de proyecto.
