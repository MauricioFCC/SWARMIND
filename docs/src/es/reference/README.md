# Referencia

Documentos de consulta de SWARMIND. Algunos son instantáneas históricas de
2026 (comparativas, listas de librerías y análisis retrospectivos) y conservan
menciones a tecnologías evaluadas o retiradas; **no describen necesariamente el
runtime actual**.

## Nota sobre nombres legacy

- El backend persistente vigente es **RuscaDB local-first** (vectores, FTS y
  grafo); SQLite-vec cubre el modo edge/offline.
- `LanceVectorStore`, `lance_schemas` y `scripts/migrate_lance_to_rusca.py`
  existen como adaptadores/importación del formato antiguo. Las menciones a
  `LanceDB` en docs API generadas desde docstrings reflejan esas clases de
  compatibilidad, no el backend por defecto.
- Las métricas de estado vigentes están en
  [`../roadmap/estado.md`](../roadmap/estado.md).

## Índice

| Documento | Contenido |
|---|---|
| [glosario.md](glosario.md) | Términos del sistema |
| [investigacion-aplicada.md](investigacion-aplicada.md) | Técnicas y papers aplicados |
| [comparativa-harness-2026.md](comparativa-harness-2026.md) | Comparativa con el ecosistema |
| [analisis-retrospectivo-2026.md](analisis-retrospectivo-2026.md) | Análisis retrospectivo |
| [referencias-academicas.md](referencias-academicas.md) | Herramientas y papers citados |
| [alpha_libraries_list.md](alpha_libraries_list.md) | Lista exploratoria de librerías |
