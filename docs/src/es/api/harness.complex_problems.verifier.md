<!-- GENERADO POR scripts/gen_docs_api.py — NO editar a mano. Regenerar con `python scripts/gen_docs_api.py`. -->

# API — `harness.complex_problems.verifier`

Verificador formal inyectado + integridad del statement (ciclo 11.17).

## `VerificationResult`

Resultado de una verificacion formal (frozen: inmutable).

## `Verifier(Protocol)`

Contrato duck-typed del verificador formal (DI, sin clase concreta).

### `verify(candidate: str) -> VerificationResult`

Certifica o rechaza ``candidate`` contra el enunciado formal.

### `check\_statement\_integrity(statement: str, required\_markers: Sequence[str]) -> tuple[str, ...]`

Anti-malformalizacion: marcadores faltantes del statement formal.

**Parámetros:**

- `statement`: Enunciado formal del problema.
- `required\_markers`: Substrings que el statement real debe contener
(nombres de teoremas, tipos, hipotesis); duplicados se
deduplican preservando el primer orden.

**Retorna:** Tupla de marcadores ausentes (vacia = integridad OK).

**Lanza:**

- `ValueError`: Si algun marcador es la cadena vacia (configuracion
del caller bugueada; no se puede evaluar '' in statement).
