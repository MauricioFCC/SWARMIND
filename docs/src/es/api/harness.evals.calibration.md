<!-- GENERADO POR scripts/gen_docs_api.py — NO editar a mano. Regenerar con `python scripts/gen_docs_api.py`. -->

# API — `harness.evals.calibration`

calibration.py — Calibracion probabilistica de la confianza (Brier/ECE/MCE).

## `DecileBin`

Bin de confianza con su calibracion agregada.

## `CalibrationReport`

Reporte inmutable de calibracion de un conjunto de pronosticos.

### `calibrate(outcomes: Sequence[tuple[float, bool]], \*, bins: int = DEFAULT\_BINS, strategy: str = DEFAULT\_BIN\_STRATEGY) -> CalibrationReport`

Calibra un conjunto de pronosticos de confianza.

### `is\_well\_calibrated(report: CalibrationReport) -> bool`

Indica si un reporte cumple los umbrales institucionales.
