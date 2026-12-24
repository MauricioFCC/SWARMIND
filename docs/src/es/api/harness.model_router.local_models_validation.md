<!-- GENERADO POR scripts/gen_docs_api.py — NO editar a mano. Regenerar con `python scripts/gen_docs_api.py`. -->

# API — `harness.model_router.local_models_validation`

Carga y validacion de la SSOT de modelos locales.

### `load\_config(path: Path = SSOT\_PATH) -> LocalModelsConfig`

Carga y valida la SSOT desde disco.

**Parámetros:**

- `path`: Ruta del YAML de la SSOT.

**Retorna:** La configuracion tipada y validada.

**Lanza:**

- `TypeError`: Si el documento de la SSOT no es un mapping.
- `ValueError`: Si el archivo no existe, no es YAML valido o viola las
invariantes de la SSOT (WHAT+WHY+WHERE).

### `validate\_config(raw: Mapping[str, Any]) -> LocalModelsConfig`

Construye y valida la config desde el mapping crudo de la SSOT.

**Parámetros:**

- `raw`: Documento YAML ya parseado.

**Retorna:** La configuracion tipada y validada.

**Lanza:**

- `ValueError`: Si falta un campo, un ``flags`` referenciado no existe,
un ``file`` esta vacio, hay ids duplicados o se viola el margen
de seguridad VRAM/ctx (WHAT+WHY+WHERE).

### `footprint\_mb(model\_id: str) -> int \| None`

Huella VRAM estimada de un modelo (fleet\_manifest o fallback).
