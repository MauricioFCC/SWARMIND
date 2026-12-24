<!-- GENERADO POR scripts/gen_docs_api.py — NO editar a mano. Regenerar con `python scripts/gen_docs_api.py`. -->

# API — `harness.security.rust_policy`

rust\_policy.py — Gate de política de seguridad Rust (determinista, sin red).

## `RustPolicyReport`

Reporte del gate de política Rust.

### `evaluate\_rust\_policy(repo: str \| Path, \*, allowlist: dict \| None = None) -> RustPolicyReport`

Evalúa la política de seguridad Rust de un repo (solo archivos, sin red).

**Parámetros:**

- `repo`: Raíz del repo Rust a auditar.
- `allowlist`: Dict con exenciones unsafe (crate/file/reason).

**Retorna:** RustPolicyReport con veredicto y hallazgos archivo:linea: motivo.
