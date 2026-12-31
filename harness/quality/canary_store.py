"""canary_store.py — Registro append-only de resultados por variante y etapa.

WHAT: persiste cada sesión evaluada (`variant`, `stage`, `success`, `critical`)
en JSONL y resume los conteos por etapa para alimentar el canary.

WHY: el canary decide con evidencia; sin un almacén de outcomes no hay datos
que evaluar. JSONL append-only es barato, greppable y a prueba de merges, igual
que el Failure Registry.

WHERE: `scripts/canary.py --record/--status`; el flujo de agentes registra el
resultado de la sesión. Spec: `docs/specs/canary-rollout.md` §8.

Coste: O(1) por escritura, O(R) al resumir (R = registros).
"""

from __future__ import annotations

import json
import logging
from dataclasses import asdict, dataclass, field
from datetime import UTC, datetime
from pathlib import Path

logger = logging.getLogger(__name__)

#: Ruta por defecto (repo-local, fuera de la memoria central).
DEFAULT_STORE = Path(__file__).resolve().parent.parent / "db" / "canary.jsonl"

#: Etapas canónicas del plan.
DEFAULT_STAGES: tuple[int, ...] = (5, 20, 50, 100)


@dataclass(frozen=True)
class CanaryOutcome:
    """Resultado de una sesión en una variante.

    Args:
        variant: Nombre del prompt/skill evaluado.
        stage: Exposición de la sesión (1..100).
        success: True si la sesión fue exitosa.
        critical: True si el fallo es crítico (fail-safe).
        timestamp: ISO 8601 del registro.
    """

    variant: str
    stage: int
    success: bool
    critical: bool = False
    timestamp: str = field(default_factory=lambda: datetime.now(UTC).isoformat())

    def to_dict(self) -> dict[str, object]:
        """Serializa el registro.

        Returns:
            Dict listo para JSONL.
        """
        return asdict(self)


@dataclass(frozen=True)
class StageCounts:
    """Conteos agregados de una etapa.

    Args:
        samples: Sesiones registradas.
        failures: Sesiones fallidas.
        criticals: Fallos críticos.
    """

    samples: int
    failures: int
    criticals: int


def _validate(variant: str, stage: int) -> None:
    """Valida variante y etapa (fail-fast tipado).

    Args:
        variant: Nombre del prompt/skill.
        stage: Exposición (1..100).

    Raises:
        ValueError: Si la variante está vacía o la etapa está fuera de rango.
    """
    if not variant.strip():
        raise ValueError("WHAT: variante vacia | WHY: no se puede agregar | WHERE: CanaryStore.record")
    if not 1 <= stage <= 100:
        raise ValueError(
            f"WHAT: stage fuera de 1..100 ({stage}) | WHY: no es una exposicion valida | WHERE: CanaryStore.record"
        )


class CanaryStore:
    """Almacén append-only de outcomes del canary.

    Args:
        path: Ruta del JSONL (por defecto ``harness/db/canary.jsonl``).
    """

    def __init__(self, path: Path | None = None) -> None:
        """Inicializa el almacén y carga los registros existentes.

        Args:
            path: Ruta del JSONL; None usa ``DEFAULT_STORE``.
        """
        self._path = Path(path) if path is not None else DEFAULT_STORE
        self._records: list[CanaryOutcome] = []
        self._load()

    def _load(self) -> None:
        """Carga registros del disco (tolerante a líneas corruptas)."""
        if not self._path.is_file():
            return
        for line in self._path.read_text(encoding="utf-8", errors="replace").splitlines():
            line = line.strip()
            if not line:
                continue
            try:
                data = json.loads(line)
                self._records.append(
                    CanaryOutcome(
                        variant=str(data["variant"]),
                        stage=int(data["stage"]),
                        success=bool(data["success"]),
                        critical=bool(data.get("critical", False)),
                        timestamp=str(data.get("timestamp", "")),
                    )
                )
            except (KeyError, TypeError, ValueError) as exc:
                logger.warning(
                    "canary_store: linea invalida en %s, omitida: %s",
                    self._path,
                    exc,
                )
                continue

    def record(
        self,
        variant: str,
        stage: int,
        success: bool,
        critical: bool = False,
    ) -> CanaryOutcome:
        """Registra un resultado y lo persiste.

        Args:
            variant: Nombre del prompt/skill.
            stage: Exposición (1..100).
            success: Resultado de la sesión.
            critical: Fallo crítico (fuerza rollback).

        Returns:
            El registro creado.

        Raises:
            ValueError: Si la variante está vacía o la etapa está fuera de rango.
        """
        _validate(variant, stage)
        outcome = CanaryOutcome(variant=variant, stage=stage, success=success, critical=critical)
        self._path.parent.mkdir(parents=True, exist_ok=True)
        with self._path.open("a", encoding="utf-8", newline="\n") as fh:
            fh.write(json.dumps(outcome.to_dict(), ensure_ascii=False) + "\n")
        self._records.append(outcome)
        return outcome

    def counts(self, variant: str, stage: int) -> StageCounts:
        """Resume los conteos de una variante en una etapa.

        Args:
            variant: Variante a resumir.
            stage: Etapa a resumir.

        Returns:
            ``StageCounts`` con muestras, fallos y críticos.
        """
        rows = [item for item in self._records if item.variant == variant and item.stage == stage]
        return StageCounts(
            samples=len(rows),
            failures=sum(1 for item in rows if not item.success),
            criticals=sum(1 for item in rows if item.critical),
        )

    def variants(self) -> tuple[str, ...]:
        """Variantes registradas (orden estable).

        Returns:
            Nombres únicos ordenados.
        """
        return tuple(sorted({item.variant for item in self._records}))

    def all_counts(self, variant: str) -> dict[int, StageCounts]:
        """Conteos por etapa de una variante.

        Args:
            variant: Variante a resumir.

        Returns:
            Mapa etapa -> conteos (solo etapas con datos).
        """
        stages = sorted({item.stage for item in self._records if item.variant == variant})
        return {stage: self.counts(variant, stage) for stage in stages}


__all__ = [
    "DEFAULT_STAGES",
    "DEFAULT_STORE",
    "CanaryOutcome",
    "CanaryStore",
    "StageCounts",
]
