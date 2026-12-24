<!-- GENERADO POR scripts/gen_docs_api.py — NO editar a mano. Regenerar con `python scripts/gen_docs_api.py`. -->

# API — `harness.gpu_accel`

GPU Acceleration Module — Swarmind Harness

### `force\_cpu() -> None`

Forzar uso de CPU incluso si hay GPU disponible.

### `force\_gpu() -> None`

Forzar uso de GPU si esta disponible.

### `to\_gpu(data: Any) -> Any`

Transferir datos a GPU si esta disponible.

**Parámetros:**

- `data`: numpy array o torch tensor.

**Retorna:** torch tensor en DEVICE si GPU activa; el dato original en CPU.

### `to\_cpu(data: Any) -> np.ndarray \| Any`

Transferir datos de GPU a CPU como numpy array.

**Parámetros:**

- `data`: torch tensor (GPU o CPU) o numpy array.

**Retorna:** numpy array equivalente.

### `get\_device\_info() -> dict[str, Any]`

Informacion estandar del dispositivo de aceleracion (health-check).

**Retorna:** Dict con: available, device, device\_name, memory\_gb,

**Retorna:** cuda\_version (si aplica) y torch\_version.

### `cosine\_similarity(a: np.ndarray, b: np.ndarray) -> float`

Similitud coseno entre dos vectores (GPU acelerada si disponible).

**Parámetros:**

- `a`: Primer vector.
- `b`: Segundo vector.

**Retorna:** Similitud coseno (0-1).

### `cosine\_similarity\_batch(query: np.ndarray, candidates: np.ndarray) -> np.ndarray`

Similitud coseno batch (query vs multiples candidatos) en GPU.

**Parámetros:**

- `query`: Vector query (1D o 2D).
- `candidates`: Matriz de candidatos (N x D).

**Retorna:** Array de similitudes (N,).

### `normalize(vectors: np.ndarray) -> np.ndarray`

Normalizar vectores L2 en GPU.

**Parámetros:**

- `vectors`: Array de vectores (N x D) o vector unico (D,).

**Retorna:** Vectores normalizados.

### `zeros(dim: int, dtype: Any = np.float32, on\_gpu: bool = False) -> np.ndarray \| Any`

Crear vector de zeros (en GPU si disponible y on\_gpu=True).

**Parámetros:**

- `dim`: Dimension del vector.
- `dtype`: Tipo de dato.
- `on\_gpu`: Si True y GPU activa, retorna torch tensor en DEVICE
(para pipelines GPU puros sin transferencias innecesarias).

**Retorna:** numpy array de zeros, o tensor en DEVICE si on\_gpu y GPU activa.

## `GPUContext`

Context manager para operaciones GPU con fallback automatico a CPU.

### `clear\_cache() -> None`

Limpiar cache de GPU.

### `get\_memory\_info() -> dict`

Informacion de uso de memoria GPU.

**Retorna:** Dict con allocated, cached, free en MB.
