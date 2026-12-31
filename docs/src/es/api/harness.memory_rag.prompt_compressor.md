<!-- GENERADO POR scripts/gen_docs_api.py — NO editar a mano. Regenerar con `python scripts/gen_docs_api.py`. -->

# API — `harness.memory_rag.prompt_compressor`

PromptCompressor — Core orchestration of prompt compression.

## `PromptCompressor(CompressionStrategies)`

Motor de compresion de prompts multi-estrategia.

### `compress(text: str, target\_ratio: float \| None = None, method: str = 'auto') -> CompressionResult`

Comprime un texto usando la mejor estrategia disponible.

**Parámetros:**

- `text`: Texto a comprimir.
- `target\_ratio`: Ratio objetivo. Usa default\_ratio si None.
- `method`: Estrategia: 'extractive', 'abstractive', 'auto'.

**Retorna:** CompressionResult con texto comprimido y metricas.

### `extractive\_compress(text: str, ratio: float = 0.5) -> str`

Compresion extractiva: elimina redundancia preservando informacion.

**Parámetros:**

- `text`: Texto a comprimir.
- `ratio`: Ratio objetivo [0,1].

**Retorna:** Texto comprimido.

### `abstractive\_compress(text: str, ratio: float = 0.5) -> str`

Compresion abstractiva: resume secciones preservando informacion clave.

**Parámetros:**

- `text`: Texto a comprimir.
- `ratio`: Ratio objetivo [0,1].

**Retorna:** Texto comprimido.

### `compress\_system\_prompt(prompt: str, max\_tokens: int = 1500) -> str`

Comprime un system prompt preservando reglas y rol.

**Parámetros:**

- `prompt`: System prompt a comprimir.
- `max\_tokens`: Maximo de tokens deseado.

**Retorna:** System prompt comprimido.

### `compress\_conversation(messages: list[dict[str, str]], max\_tokens: int = 4000, preserve\_system: bool = True) -> list[dict[str, str]]`

Comprime una conversacion multi-turno.

**Parámetros:**

- `messages`: Lista de mensajes {role, content}.
- `max\_tokens`: Maximo de tokens total.
- `preserve\_system`: Preservar mensajes system.

**Retorna:** Lista de mensajes comprimidos.

### `allocate\_budget(sections: dict[str, str], total\_tokens: int) -> TokenBudget`

Asigna presupuesto de tokens entre secciones.

**Parámetros:**

- `sections`: Mapa de nombre -> contenido.
- `total\_tokens`: Tokens totales disponibles.

**Retorna:** TokenBudget con asignacion por seccion.

### `get\_stats() -> dict[str, int]`

Retorna estadisticas de compresion.

**Retorna:** Dict con total\_compressions, extractive\_count, etc.

### `clear\_cache() -> int`

Limpia el cache interno.

**Retorna:** Numero de entradas eliminadas.
