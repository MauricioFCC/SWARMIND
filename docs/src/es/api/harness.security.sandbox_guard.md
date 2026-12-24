<!-- GENERADO POR scripts/gen_docs_api.py — NO editar a mano. Regenerar con `python scripts/gen_docs_api.py`. -->

# API — `harness.security.sandbox_guard`

sandbox\_guard — Guardián anti reward-hacking de comandos (ADR-0055).

## `SandboxDecision`

Decisión del guard sobre un comando.

### `check\_command(command: str, \*, allow\_network: bool = False) -> SandboxDecision`

Evalúa si un comando shell puede ejecutarse en el sandbox.
