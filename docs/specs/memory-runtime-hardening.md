# Spec — Endurecimiento del runtime de memoria (resolución, cifrado, gobierno, versión)

> Estado: **nueva** (2026-11-30, ciclo frontera FR-0010 verificación de memoria).
> Dueño: `harness/memory_rag/` + `scripts/verify_swarmind_setup.py`.
> Research: `docs/research/frontier-2026-11-30-memory-runtime.md`.

## 1. Objetivo

Que la memoria central (`<Documents>/Memory_Proyects`) sea la única que se usa
**sin depender de variables de entorno**, que las capacidades de RuscaDB
disponibles en la DLL estén aplicadas (o documentadas como opt-in con motivo), y
que la validación de versión cubra también la copia global que carga opencode.

## 2. Problema

1. `MemoryConfig` resuelve `lancedb_path` (legado) pero **no** `ruscadb_path`:
   sin `RUSCADB_PATH` el store abre `<repo>/harness/db/ruscadb.db` y la memoria
   se divide en dos bases sin aviso.
2. `RuscaDBStore.open_encrypted_store()` construye el objeto con `__new__` y un
   subconjunto de atributos: falla con `AttributeError: _index_governance`. La
   capacidad de cifrado del motor queda inutilizable y sin tests.
3. `MemoryGuard` (validación de schema, cuarentena, `trust_tier`) existe pero
   ninguna ruta de producción lo inyecta: OWASP ASI06 (memory poisoning) queda
   sin mitigación activa.
4. `verify_swarmind_setup.py` documenta `--dry-run` pero no lo acepta, y no
   verifica que la copia global (`~/.config/opencode`) esté en la misma versión
   que el repo.

## 3. Diseño

### 3.1 Resolución de la memoria central

`MemoryConfig.__post_init__` resuelve `ruscadb_path` con prioridad:

1. valor explícito (constructor o `RUSCADB_PATH`),
2. `ruscadb_path` de `.swarmind_config.json`,
3. `<memory_root>/data/ruscadb.db`,
4. `""` (legacy: el store cae a repo-local con warning ya existente).

`memory_root` se toma de `MEMORY_ROOT` o del `memory_root` del config. Sin
config ni env, el comportamiento actual no cambia.

### 3.2 Cifrado reutilizable

`RuscaDBStore` separa la inicialización de estado en métodos privados
(`_init_paths`, `_init_governance`, `_init_tuning`, `_init_telemetry`) y el
`open` del handle (`_open_handle`). `open_encrypted_store` es un `classmethod`
que ejecuta la misma inicialización y abre con `ruscadb_open_encrypted`.

### 3.3 Write gate opt-in (ASI06)

- `MemoryGuard(schemas, allow_unknown=True)`: colecciones sin esquema pasan sin
  cambios (no rompe memoria existente); las gobernadas se validan.
- `load_schemas(path)`: JSON `{"coleccion": {"campo": "str|int|float|bool|list|dict"}}`.
- `guard_from_env()`: activo cuando `SWARMIND_MEMORY_GUARD` ∈ {`1`,`true`,`on`};
  esquemas desde `SWARMIND_MEMORY_SCHEMAS` (si falta, `{}`).
- `RuscaDBStore.__init__` inyecta el guard de entorno si no se pasó uno.
  El modo estricto sigue en `SWARMIND_MEMORY_GUARD_STRICT`.

### 3.4 Validación de versión

`verify_swarmind_setup.py` añade el check `version_parity`:
`pyproject.toml` del repo vs `.swarmind/install.json` de la instalación global.
Mismatch → FAIL con WHAT/WHY/WHERE. Sin repo disponible → SKIP informativo.

## 4. Criterios de aceptación

- **AC-MR1** — Sin `RUSCADB_PATH`/`MEMORY_ROOT` y con `.swarmind_config.json`
  válido, `MemoryConfig().ruscadb_path` apunta al `ruscadb_path` del config.
- **AC-MR2** — Sin `ruscadb_path` en el config, se usa
  `<memory_root>/data/ruscadb.db`; sin config ni env, sigue siendo `""`.
- **AC-MR3** — Un valor explícito en el constructor gana al config y al env.
- **AC-MR4** — `open_encrypted_store` crea la base, crea colecciones, permite
  `insert`/`get`/`search` y una passphrase incorrecta lanza `RuscadbError`.
- **AC-MR5** — Con `SWARMIND_MEMORY_GUARD=1` y un esquema para la colección, un
  record con campo extra queda en cuarentena (`trust_tier=quarantined`) y en
  modo estricto lanza `ValueError` con WHAT/WHY/WHERE.
- **AC-MR6** — Con el guard activo, una colección sin esquema se escribe sin
  cambios (pass-through); sin la variable de entorno no hay guard.
- **AC-MR7** — `load_schemas` con JSON inválido o tipo desconocido lanza
  `ValueError` con WHAT/WHY/WHERE.
- **AC-MR8** — `verify_swarmind_setup --dry-run` se acepta y no escribe; el
  check `version_parity` reporta OK cuando repo y sello coinciden y FAIL cuando
  difieren.
- **AC-MR9** — Un embedding `float32` real (valores con exponente) se inserta y
  `search` devuelve la fila esperada, no `[]` (antes el literal RQL se
  serializaba con `1e-05` y el parser lo rechazaba).

## 5. Propiedades (PBT)

- **P1 (idempotencia)**: resolver dos veces el mismo estado devuelve la misma
  ruta (sin depender del orden de llamadas).
- **P2 (monotonía de prioridad)**: si hay valor explícito, la ruta resultante es
  exactamente ese valor, con o sin config presente.
- **P3 (pass-through)**: para cualquier colección sin esquema, el record
  devuelto por `guard_write` es igual al de entrada (misma clave/valor).

## 6. Complejidad

- Resolución: `O(1)` tiempo y `O(1)` memoria (2 lecturas por proceso).
- Cifrado: `O(1)` (misma apertura que el store normal, sin estado duplicado).
- Write gate: `O(campos)` por escritura; `O(1)` si está apagado.
- Check de versión: `O(1)` (2 archivos).

## 7. Riesgos

- Passphrase de cifrado olvidada = datos irrecuperables: cifrado es opt-in y la
  documentación lo declara.
- El guard con `allow_unknown=True` no protege colecciones sin esquema: se
  documenta como política (registrar esquemas es responsabilidad del operador).
- La paridad de versión solo aplica cuando el repo está accesible; en equipos
  con solo la copia global se omite con un mensaje explícito.
