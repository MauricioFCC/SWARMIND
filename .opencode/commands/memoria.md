---
description: Memoria global - buscar en el catalogo, registrar feedback y revisar gaps
---

Consulta: $ARGUMENTS

Cierra el ciclo MEM de AGENTS.md sobre la memoria global (`Memory_Proyects/data`):

1. **Buscar**: `python scripts/knowledge_catalog.py search "$ARGUMENTS"`; anota
   los `catalog_id` devueltos y aplicalos si responden la consulta.
2. **Feedback**: `python scripts/knowledge_catalog.py feedback "$ARGUMENTS" --ids <ids> --outcome useful|stale|missing --note "<que se aplico o falto>"`.
3. **Gaps**: si el outcome es missing o stale, ejecuta
   `python scripts/knowledge_catalog.py gaps` y documenta la fuente faltante o
   la correccion propuesta en la nota (sin inventar cifras).
4. Reporta: query, ids usados, outcome, gap y siguiente accion verificable.
