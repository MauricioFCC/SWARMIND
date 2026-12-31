<!-- GENERADO POR scripts/gen_docs_api.py — NO editar a mano. Regenerar con `python scripts/gen_docs_api.py`. -->

# API — `harness.gpu_optimize`

GPU Optimization Module — Swarmind Acceleration Engine.

### `gpu\_embedding(text: str, texts: list[str] \| None = None, dim: int = 384) -> np.ndarray`

Generación de embeddings acelerada por GPU.

**Parámetros:**

- `text`: Texto único a embedder.
- `texts`: Lista opcional de textos para batch processing.
- `dim`: Dimensión del embedding (default: 384).

**Retorna:** Vector de embedding (1D si text, 2D si texts).

### `gpu\_similarity\_search(query: np.ndarray, candidates: np.ndarray, top\_k: int = 5, threshold: float = 0.0, min\_gpu\_size: int = 10000) -> list[tuple[int, float]]`

Búsqueda por similitud coseno con enrutamiento inteligente CPU/GPU.

**Parámetros:**

- `query`: Vector query (1D).
- `candidates`: Matriz de candidatos (N x D).
- `top\_k`: Número de resultados a retornar.
- `threshold`: Umbral mínimo de similitud.
- `min\_gpu\_size`: Mínimo de vectores para usar GPU (default: 10000).

**Retorna:** Lista de (índice, similitud) ordenada por similitud descendente.

### `batch\_embed\_messages(messages: list[str], dim: int = 384) -> np.ndarray`

Generar embeddings para múltiples mensajes en batch (GPU si disponible).

**Parámetros:**

- `messages`: Lista de mensajes.
- `dim`: Dimensión del embedding.

**Retorna:** Matriz (N, dim) de embeddings.

### `gpu\_self\_test() -> dict`

Ejecutar autodiagnóstico GPU y retornar métricas de rendimiento.

**Retorna:** Dict con métricas: device, vector\_ops\_ms, embedding\_ms, speedup.
