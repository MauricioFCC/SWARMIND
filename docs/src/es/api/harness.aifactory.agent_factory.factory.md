<!-- GENERADO POR scripts/gen_docs_api.py — NO editar a mano. Regenerar con `python scripts/gen_docs_api.py`. -->

# API — `harness.aifactory.agent_factory.factory`

OnDemandAgentFactory — orquestador del pipeline de generacion.

## `OnDemandAgentFactory(\_MarkdownRenderMixin)`

Genera definiciones de agentes opencode nativas on-demand.

### `generate(task: str, \*, registry: AgentTemplateRegistry \| None = None, agent\_name: str \| None = None, model: str \| None = None, budget: int \| None = None, parent\_agent\_id: str \| None = None) -> GeneratedAgent`

Genera un agente opencode nativo para la tarea dada.
