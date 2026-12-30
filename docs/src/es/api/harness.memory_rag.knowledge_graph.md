<!-- GENERADO POR scripts/gen_docs_api.py — NO editar a mano. Regenerar con `python scripts/gen_docs_api.py`. -->

# API — `harness.memory_rag.knowledge_graph`

Knowledge Graph — Grafo de conocimiento local-first para Swarmind.

## `KnowledgeGraph`

Grafo de conocimiento local-first para Swarmind.

### `add\_node(node\_id: str, node\_type: str = 'concept', metadata: dict[str, Any] \| None = None) -> None`

Agregar un nodo al grafo.

**Parámetros:**

- `node\_id`: Identificador unico (ej: "skill:rust-lang").
- `node\_type`: Tipo de nodo (agent, skill, adr, concept, decision, paper).
- `metadata`: Metadatos adicionales del nodo.

### `remove\_node(node\_id: str) -> bool`

Elimina un nodo y sus aristas incidentes del grafo.

**Parámetros:**

- `node\_id`: Identificador del nodo a eliminar.

**Retorna:** True si el nodo existia y se elimino; False en caso contrario.

### `connect(source: str, target: str, relation: str, weight: float = 1.0, metadata: dict[str, Any] \| None = None) -> None`

Conectar dos nodos con una relacion.

**Parámetros:**

- `source`: Nodo origen.
- `target`: Nodo destino.
- `relation`: Tipo de relacion (uses, implements, depends, related\_to, etc.).
- `weight`: Peso de la relacion (0-1).
- `metadata`: Metadatos adicionales.

### `query(node: str, relation: str \| None = None, node\_type: str \| None = None, max\_depth: int = 1, reverse: bool = False) -> list[dict[str, Any]]`

Consultar el grafo desde un nodo.

**Parámetros:**

- `node`: Nodo de inicio.
- `relation`: Filtrar por tipo de relacion.
- `node\_type`: Filtrar por tipo de nodo destino.
- `max\_depth`: Profundidad maxima de busqueda (1 = solo vecinos directos).
- `reverse`: Si True, busca aristas entrantes en vez de salientes.

**Retorna:** Lista de nodos encontrados con sus relaciones.

### `neighbors(node\_id: str, \*, reverse: bool = False) -> list[str]`

IDs de vecinos directos de un nodo (salientes o entrantes).

**Parámetros:**

- `node\_id`: Nodo de inicio.
- `reverse`: Si True, devuelve predecesores (aristas entrantes).

**Retorna:** Lista de IDs de vecinos (vacía si el nodo no existe).

### `find\_path(source: str, target: str, max\_length: int = 5) -> list[list[dict[str, Any]]]`

Encontrar caminos entre dos nodos.

**Parámetros:**

- `source`: Nodo origen.
- `target`: Nodo destino.
- `max\_length`: Longitud maxima del camino.

**Retorna:** Lista de caminos, cada camino es una lista de aristas.

### `get\_stats() -> dict[str, Any]`

Obtener estadisticas del grafo.

### `search\_by\_metadata(key: str, value: Any, node\_type: str \| None = None) -> list[str]`

Buscar nodos por metadatos.

**Parámetros:**

- `key`: Clave del metadata.
- `value`: Valor a buscar.
- `node\_type`: Filtrar por tipo de nodo.

**Retorna:** Lista de IDs de nodos que coinciden.

### `save(path: Path \| None = None) -> None`

Guardar el grafo a JSON.

**Parámetros:**

- `path`: Ruta del archivo. Si no se especifica, usa la del constructor.

### `load(path: Path \| None = None) -> bool`

Cargar el grafo desde JSON.

**Parámetros:**

- `path`: Ruta del archivo.

**Retorna:** True si se cargo correctamente.

### `seed\_from\_skills(skills\_dir: Path) -> int`

Poblar el grafo desde los skills en .opencode/skills/.

**Parámetros:**

- `skills\_dir`: Directorio con los skills.

**Retorna:** Numero de conexiones creadas.

### `seed\_from\_adrs(adrs\_dir: Path) -> int`

Poblar el grafo desde los ADRs en docs/src/adr/.

**Parámetros:**

- `adrs\_dir`: Directorio con los ADRs.

**Retorna:** Numero de conexiones creadas.
