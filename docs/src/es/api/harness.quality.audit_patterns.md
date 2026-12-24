<!-- GENERADO POR scripts/gen_docs_api.py — NO editar a mano. Regenerar con `python scripts/gen_docs_api.py`. -->

# API — `harness.quality.audit_patterns`

Patrones de auditoria compartidos por ``scripts/quality\_audit.py`` (SP-20).

### `is\_except\_pass\_line(line: str) -> bool`

Indica si una linea contiene un handler ``except`` con ``pass``.

**Parámetros:**

- `line`: Linea de codigo fuente.

**Retorna:** True si, quitando comentarios, queda un handler ``except`` cuyo

**Retorna:** cuerpo es ``pass``. Una linea que solo es comentario devuelve False.
