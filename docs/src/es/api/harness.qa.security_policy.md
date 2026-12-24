<!-- GENERADO POR scripts/gen_docs_api.py — NO editar a mano. Regenerar con `python scripts/gen_docs_api.py`. -->

# API — `harness.qa.security_policy`

SecurityPolicyScanner — politica de seguridad de paths portables (ADR-0035).

## `SecurityFinding`

Violacion de la politica de seguridad.

## `SecurityPolicyScanner`

Escanea un repositorio y reporta violaciones de la politica.

### `scan() -> list[SecurityFinding]`

Escanea todos los archivos del repositorio.

**Retorna:** Lista de SecurityFinding ordenada por archivo y linea.

### `has\_violations(findings: list[SecurityFinding] \| None = None) -> bool`

True si hay violaciones (por defecto escanea el repo).

### `print\_report(findings: list[SecurityFinding] \| None = None) -> str`

Genera un reporte legible de violaciones.

**Parámetros:**

- `findings`: lista de hallazgos (por defecto escanea el repo).

**Retorna:** Texto del reporte listo para imprimir.
