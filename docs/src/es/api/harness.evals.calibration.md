<!-- GENERADO POR scripts/gen_docs_api.py — NO editar a mano. Regenerar con `python scripts/gen_docs_api.py`. -->

# API — `harness.evals.calibration`

calibration.py — Calibracion probabilistica de la confianza (Brier/ECE/MCE).

## `DecileBin`

Bin de confianza con su calibracion agregada.

## `CalibrationReport`

Reporte inmutable de calibracion de un conjunto de pronosticos.

### `calibrate(outcomes: Sequence[tuple[float, bool]], \*, bins: int = DEFAULT\_BINS, strategy: str = DEFAULT\_BIN\_STRATEGY) -> CalibrationReport`

Calibra un conjunto de pronosticos de confianza.

**Parámetros:**

- `outcomes`: Secuencia de ``(confianza p en [0,1], acierto y bool)``.
- `bins`: Numero de bins (por defecto ``DEFAULT\_BINS``).
- `strategy`: Estrategia de bineado; por defecto ``equal\_mass`` (frontera).

**Retorna:** ``CalibrationReport`` con Brier, ECE, MCE, hit rate y bins.

**Lanza:**

- `ValueError`: Si ``bins < 1``, estrategia desconocida, menos de
``MIN\_POINTS`` puntos, o confianza/acierto fuera de rango.

### `is\_well\_calibrated(report: CalibrationReport) -> bool`

Indica si un reporte cumple los umbrales institucionales.

**Parámetros:**

- `report`: Reporte devuelto por :func:`calibrate`.

**Retorna:** ``True`` si ``brier <= GOOD\_BRIER\_MAX`` y ``ece <= ECE\_MAX``.
