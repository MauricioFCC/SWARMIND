# Spec — RuscaDB como único backend de memoria (retiro de LanceDB)

> Estado: **implementada** (2026-11-30, ciclo FR-0010 verificación de memoria).
> Dueño: `harness/memory_rag/` + `harness/orchestrator/task_manager.py`.
> Research: `docs/research/frontier-2026-11-30-memory-runtime.md`.
> ADR: `docs/adr/adr-0111-ruscadb-unico-backend-2026.md`.

## 1. Objetivo

Que ningún camino de producción pueda seleccionar, importar o depender de
LanceDB: la memoria, la búsqueda y el tablero de tareas usan RuscaDB (motor
nativo embebido). LanceDB queda solo como herramienta de importación legacy,
fuera del runtime y fuera de las dependencias por defecto.

## 2. Problema

- La factory ofrecía `ruscadb | lancedb | memory`; `VECTOR_BACKEND=lancedb`
  reactivaba el motor legacy sin aviso.
- `memory_bootstrap` creaba `data/lancedb` y un config sin `ruscadb_path`, de
  modo que instalaciones nuevas nacían apuntando al formato viejo.
- El health-check aceptaba “memoria OK” con solo colecciones `.lance`.
- `TaskManager` usaba LanceDB cuando el paquete estaba instalado, con SQLite
  solo como fallback.
- `doc_ingester` exigía `lancedb` incluso cuando el store era RuscaDB.
- Dos motores en paralelo ⇒ dos SSOT, migraciones manuales y una dependencia
  opcional de ~100 MB de wheel.

## 3. Diseño

| Superficie | Contrato nuevo |
|---|---|
| `vector_store_factory` | `SUPPORTED_BACKENDS=("ruscadb","memory")`; `lancedb`/`lance` en `RETIRED_BACKENDS` → `ValueError` con instrucción de migración |
| `MemoryConfig` | `MemoryBackend` sin `LANCEDB`; `_missing_("lancedb")` mapea a `RUSCADB` con warning (configs viejas arrancan) |
| `memory_bootstrap` | crea `<root>/data` + `ruscadb_path` + `vector_backend=ruscadb` en el config |
| `verify_swarmind_setup` | memoria = colecciones RuscaDB; un directorio `.lance` no cuenta como memoria |
| `TaskManager` | SQLite (`tasks_board.sqlite`) es el único almacén del tablero |
| `doc_ingester` | sin gate de LanceDB: el store inyectado decide el motor |
| `pyproject` | extra `lancedb` renombrada a `legacy-lance` (solo tests de importación) |
| tests legacy | `pytest.importorskip("lancedb")` en los módulos que ejercitan persistencia Lance |

## 4. Criterios de aceptación

- **AC-RU1** — `get_vector_store(backend="lancedb")` lanza `ValueError` cuyo
  mensaje contiene `backend_retirado` y `migrate_lance_to_rusca`.
- **AC-RU2** — `MemoryBackend("lancedb")` devuelve `RUSCADB` y emite warning;
  `MemoryBackend("ruscadb")` y `("memory")` se mantienen.
- **AC-RU3** — `bootstrap_memory()` crea `<root>/data` y un config con
  `ruscadb_path` y `vector_backend="ruscadb"`; no crea `data/lancedb`.
- **AC-RU4** — `check_memory_central` con solo `.lance` devuelve `ok=False` y
  menciona RuscaDB; con RuscaDB devuelve `ok=True`.
- **AC-RU5** — `TaskManager` usa SQLite aun con `lancedb` instalado.
- **AC-RU6** — `ingest_directory` no requiere `lancedb` (sin gate).
- **AC-RU7** — Sin el extra `legacy-lance`, los tests de persistencia Lance se
  saltan (no fallan) y el resto de la suite pasa.

## 5. Propiedades (PBT)

- **P1 (fail-closed)**: cualquier backend fuera de `SUPPORTED_BACKENDS` o en
  `RETIRED_BACKENDS` lanza `ValueError`; nunca construye un store legacy.
- **P2 (idempotencia del bootstrap)**: ejecutar `bootstrap_memory()` dos veces
  no cambia el config ni duplica directorios.

## 6. Complejidad

- Selección de backend: `O(1)` (dict de retirados + tupla soportada).
- Bootstrap: `O(1)` (mkdir idempotente + un archivo).
- Sin cambio en las rutas de lectura/escritura.

## 7. Riesgos

- Configs antiguas con `"backend": "lancedb"` siguen funcionando (mapeo), pero
  con una advertencia explícita.
- Los datos históricos en `.lance` requieren `scripts/migrate_lance_to_rusca.py`
  (herramienta de importación, no runtime). Sin el extra instalado, el script
  falla cerrado con instrucción de instalación.
- El borrado físico de `harness/memory_rag/lance_vector_store/` queda como paso
  posterior (el doble in-memory se usa en tests y el paquete legacy todavía es
  importado por módulos no ejecutados).
