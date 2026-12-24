<!-- GENERADO POR scripts/gen_docs_api.py — NO editar a mano. Regenerar con `python scripts/gen_docs_api.py`. -->

# API — `harness.model_router.unsloth_client`

unsloth\_client.py — Cliente del llama-server de Unsloth Desktop (ADR-0099).

## `UnslothError(RuntimeError)`

Error de comunicacion con Unsloth (WHAT+WHY+WHERE en mensaje).

## `UnslothConfig`

Config del endpoint (sin secretos hardcodeados).

### `discover\_base\_url(ports: tuple[int, ...] = CANDIDATE\_PORTS, probe: Callable[[int], bool] \| None = None) -> str \| None`

Descubre el llama-server probando /health en puertos candidatos.

**Parámetros:**

- `ports`: Puertos a probar en orden.
- `probe`: Callable (port) -> True si hay servidor (inyectable tests).

**Retorna:** base\_url del primero que responde, o None si ninguno.

## `UnslothClient`

Cliente del llama-server de Unsloth (descubierto, no hardcodeado).

### `discover(ports: tuple[int, ...] = CANDIDATE\_PORTS, api\_key: str \| None = None) -> UnslothClient \| None`

Descubre el servidor y retorna cliente, o None si no hay.

**Parámetros:**

- `ports`: Puertos candidatos.
- `api\_key`: Solo gateway remoto.

**Retorna:** Cliente listo o None (apagado).

### `is\_available() -> bool`

True si /health responde ok (nunca lanza).

**Retorna:** Disponibilidad del servidor.

### `list\_models() -> list[str]`

Modelos servidos (ids del manifest, pueden ser largos).

**Retorna:** Lista de ids.

**Lanza:**

- `UnslothError`: Si el servidor falla.

### `generate(model: str, prompt: str, max\_tokens: int = 512, timeout\_s: float = DEFAULT\_TIMEOUT\_S) -> str`

Genera via /v1/chat/completions (content o reasoning\_content).

**Parámetros:**

- `model`: Id del modelo (tal cual lo anuncia /v1/models).
- `prompt`: Prompt de usuario (no vacio).
- `max\_tokens`: Tope de salida.
- `timeout\_s`: Timeout (los locales con reasoning tardan).

**Retorna:** Texto (content, o reasoning\_content si content vacio).

**Lanza:**

- `ValueError`: Si el prompt esta vacio.
- `UnslothError`: Si el servidor falla.
