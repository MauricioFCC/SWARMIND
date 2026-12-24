<!-- GENERADO POR scripts/gen_docs_api.py — NO editar a mano. Regenerar con `python scripts/gen_docs_api.py`. -->

# API — `harness.security.sandbox_guard`

sandbox\_guard — Guardián anti reward-hacking de comandos (ADR-0055).

## `SandboxDecision`

Decisión del guard sobre un comando.

### `check\_command(command: str, \*, allow\_network: bool = False) -> SandboxDecision`

Evalúa si un comando shell puede ejecutarse en el sandbox.

**Parámetros:**

- `command`: Línea de comando completa que el agente quiere ejecutar.
- `allow\_network`: Override explícito que desactiva SOLO las reglas de
red (las reglas git-history siguen activas).

**Retorna:** SandboxDecision inmutable; `allowed=True` con reason vacía si pasa.

**Lanza:**

- `ValueError`: si command es vacío o no es string no-blank
(WHAT vacío / WHY nada que evaluar / WHERE argumento).
