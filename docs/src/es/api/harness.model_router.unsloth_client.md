<!-- GENERADO POR scripts/gen_docs_api.py — NO editar a mano. Regenerar con `python scripts/gen_docs_api.py`. -->

# API — `harness.model_router.unsloth_client`

unsloth\_client.py — Cliente del llama-server de Unsloth Desktop (ADR-0099).

## `UnslothError(RuntimeError)`

Error de comunicacion con Unsloth (WHAT+WHY+WHERE en mensaje).

## `UnslothConfig`

Config del endpoint (sin secretos hardcodeados).

### `discover\_base\_url(ports: tuple[int, ...] = CANDIDATE\_PORTS, probe: Callable[[int], bool] \| None = None) -> str \| None`

Descubre el llama-server probando /health en puertos candidatos.

## `UnslothClient`

Cliente del llama-server de Unsloth (descubierto, no hardcodeado).

### `discover(ports: tuple[int, ...] = CANDIDATE\_PORTS, api\_key: str \| None = None) -> UnslothClient \| None`

Descubre el servidor y retorna cliente, o None si no hay.

### `is\_available() -> bool`

True si /health responde ok (nunca lanza).

### `list\_models() -> list[str]`

Modelos servidos (ids del manifest, pueden ser largos).

### `generate(model: str, prompt: str, max\_tokens: int = 512, timeout\_s: float = DEFAULT\_TIMEOUT\_S) -> str`

Genera via /v1/chat/completions (content o reasoning\_content).
