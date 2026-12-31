<!-- GENERADO POR scripts/gen_docs_api.py — NO editar a mano. Regenerar con `python scripts/gen_docs_api.py`. -->

# API — `harness.reverse_engineering.evidence`

Evidencia verificable: el tipo de resultado que produce toda observación.

## `Confidence(str, Enum)`

Grado de certeza de una evidencia.

## `Authority(str, Enum)`

Origen de la autoridad de una evidencia.

## `CoverageStatus(str, Enum)`

Cobertura del espacio examinado.

## `EvidenceTampered(ValueError)`

El id almacenado no coincide con el contenido (posible manipulación).

## `Limitation`

Algo que el análisis no pudo establecer o dejó fuera a propósito.

## `Coverage`

Cuánto del espacio se examinó.

## `Location`

Un lugar del artefacto al que apunta la evidencia.

## `Subject`

Sobre qué es la evidencia.

## `Environment`

Condiciones en las que se hizo la observación.

## `Evidence`

Una observación con id derivado del contenido.

### `compute\_id() -> str`

Calcula ``ev\_<sha256>`` excluyendo campos de presentación.

### `verify() -> bool`

True si el ``id`` guardado coincide con el contenido actual.

### `seal() -> Evidence`

Asigna el id calculado (idempotente).

### `to\_dict() -> dict[str, Any]`

Serializa la evidencia (omite campos opcionales vacíos como Rust).

### `from\_dict(data: dict[str, Any]) -> Evidence`

Reconstruye una evidencia desde su representación serializada.

## `EvidenceLedger`

Registro append-only de evidencias, indexado por id.

### `add(evidence: Evidence) -> str`

Añade (o reutiliza) una evidencia y devuelve su id.

**Parámetros:**

- `evidence`: Registro a añadir; si no tiene id se sella.

**Retorna:** Id ``ev\_...`` de la evidencia.

**Lanza:**

- `EvidenceTampered`: Si el id no corresponde al contenido.

### `get(evidence\_id: str) -> Evidence \| None`

Devuelve la evidencia por id o ``None``.

### `require(evidence\_id: str) -> Evidence`

Devuelve la evidencia o lanza ``KeyError`` con remediación.

### `ids() -> list[str]`

Ids registrados (orden de inserción).

### `extend(records: Iterable[Evidence]) -> None`

Añade varias evidencias (falla si alguna está manipulada).

### `to\_jsonl() -> str`

Exporta el ledger como JSON Lines (un registro por línea).

### `save(path: Path) -> None`

Escribe el ledger en ``path`` de forma atómica.

### `load(path: Path) -> EvidenceLedger`

Carga y verifica un ledger JSONL (detecta manipulación).
