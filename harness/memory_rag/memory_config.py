"""
Memory Configuration — configuración modular del sistema de memoria.

Permite:
  - Configurar rutas de LanceDB y de la memoria central
  - Cambiar backend (LanceDB / memoria)
  - Ajustar dimensiones de embedding
  - Activar/desactivar colecciones de telemetría y KPIs

Uso:
    from harness.memory_rag.memory_config import MemoryConfig

    # Default: usa LanceDB en harness/db/lancedb/
    config = MemoryConfig()

    # Custom: apunta a la memoria central (rutas portables via MEMORY_ROOT/
    # LANCEDB_PATH o el .swarmind_config.json de la memoria central)
    config = MemoryConfig(
        backend="lancedb",
        lancedb_path="<ruta-a-lancedb>",
    )

    # Modo memoria (sin persistencia)
    config = MemoryConfig(backend="memory")
"""

from __future__ import annotations

import json
import logging
import os
from dataclasses import asdict, dataclass, field
from enum import Enum
from pathlib import Path

logger = logging.getLogger(__name__)


# ---------------------------------------------------------------------------
# Memoria central (SSOT: .swarmind_config.json de backup_memory.py)
# ---------------------------------------------------------------------------

# Rutas canonicas por convencion (SIEMPRE overrideables via env:
# MEMORY_ROOT / LANCEDB_PATH). No son hardcode de produccion:
# son el fallback documentado cuando no hay config explicita.
_MEMORY_ROOT_ENV = "MEMORY_ROOT"
_LANCEDB_PATH_ENV = "LANCEDB_PATH"
_DOCUMENTS_DIR = "Documents"
_DEFAULT_MEMORY_ROOT = "Memory_Proyects"


def _safe_home() -> Path | None:
    """Path.home() resiliente: None si el entorno no define HOME.

    WHY: entornos CI/headless pueden carecer de HOME/USERPROFILE; el harness
    no debe crashear al construir MemoryConfig, sino degradar a env/defaults.
    WHERE: memory_config._safe_home
    """
    try:
        return Path.home()
    except (RuntimeError, OSError) as exc:
        logger.debug(
            "memory_config: WHAT=home no disponible; WHY=%s; WHERE=_safe_home",
            exc,
        )
        return None


def _discover_swarmind_config() -> Path | None:
    """Localiza el .swarmind_config.json de la memoria central.

    Prioridad de busqueda (nada hardcode en produccion; todo configurable):
      1. Variable MEMORY_ROOT (SSOT del root de la memoria central).
      2. ~/Documents/Memory_Proyects (canonica, fallback documentado).

    Returns:
        Ruta al .swarmind_config.json, o None si no existe.
    """
    env_root = os.environ.get(_MEMORY_ROOT_ENV, "")
    candidates: list[Path] = []
    if env_root:
        candidates.append(Path(env_root) / ".swarmind_config.json")
    home = _safe_home()
    if home is not None:
        candidates.append(home / _DOCUMENTS_DIR / _DEFAULT_MEMORY_ROOT / ".swarmind_config.json")
    for candidate in candidates:
        if candidate.is_file():
            return candidate
    return None


def _config_payload() -> dict[str, object] | None:
    """Lee el `.swarmind_config.json` de la memoria central (si existe).

    Returns:
        Dict con la configuración, o ``None`` si no hay archivo legible.
    """
    config_path = _discover_swarmind_config()
    if config_path is None:
        return None
    try:
        data = json.loads(config_path.read_text(encoding="utf-8"))
    except (OSError, ValueError) as exc:
        logger.warning(
            "No se pudo leer %s: %s. WHY: config corrupta o inaccesible. WHERE: memory_config._config_payload",
            config_path,
            exc,
        )
        return None
    return data if isinstance(data, dict) else None


def _ruscadb_path_from_config() -> str | None:
    """Resuelve la ruta de RuscaDB desde la configuración de la memoria central.

    Prioridad: ``ruscadb_path`` explícito del config, luego
    ``<memory_root>/data/ruscadb.db`` cuando el directorio de datos existe.

    Returns:
        Ruta configurada, o ``None`` si no hay config o no declara memoria.
    """
    data = _config_payload()
    if data is None:
        return None
    configured = data.get("ruscadb_path")
    if configured:
        return str(configured)
    root = data.get("memory_root")
    if root and (Path(str(root)) / "data").is_dir():
        return str(Path(str(root)) / "data" / "ruscadb.db")
    return None


def _memory_root_from_config() -> str | None:
    """Extrae memory_root del .swarmind_config.json (si existe).

    Returns:
        Ruta del memory_root, o None si no hay config valida.
    """
    data = _config_payload()
    if data is None:
        return None
    root = data.get("memory_root")
    if root and Path(str(root)).is_dir():
        return str(Path(str(root)))
    return None


# ---------------------------------------------------------------------------
# Enums
# ---------------------------------------------------------------------------


class MemoryBackend(str, Enum):
    RUSCADB = "ruscadb"  # RuscaDB (multi-modelo + vector, Rust) — UNICO
    MEMORY = "memory"  # In-memory (sin persistencia, solo tests)

    @classmethod
    def _missing_(cls, value: object) -> MemoryBackend | None:
        """Mapea backends retirados (``lancedb``) a RuscaDB con aviso.

        LanceDB salio de la ecuacion (ADR-0111): un config viejo que lo
        declare sigue arrancando, pero sobre RuscaDB.

        Args:
            value: Valor crudo recibido por el enum.

        Returns:
            ``MemoryBackend.RUSCADB`` para valores retirados; ``None`` si el
            valor no es conocido (el enum lanza ``ValueError``).
        """
        if str(value).lower() in {"lancedb", "lance"}:
            logger.warning(
                "WHAT: backend 'lancedb' retirado; usando RuscaDB "
                "(WHY: ADR-0111 unico backend; WHERE: MemoryBackend._missing_)"
            )
            return cls.RUSCADB
        return None


class TelemetryLevel(str, Enum):
    OFF = "off"  # No guardar telemetría
    BASIC = "basic"  # Solo eventos principales
    FULL = "full"  # Todos los eventos + vectores


# ---------------------------------------------------------------------------
# Config dataclass
# ---------------------------------------------------------------------------


def _resolve_lancedb_path(memory_root: str | None) -> str:
    """Resuelve lancedb_path: memoria central o legado local con aviso.

    Args:
        memory_root: Ruta de la memoria central o None si no hay config.

    Returns:
        Ruta de LanceDB a usar.
    """
    central_db = (
        Path(memory_root) / "data" / "lancedb"
        if memory_root and (Path(memory_root) / "data" / "lancedb").is_dir()
        else None
    )
    if central_db is not None:
        return str(central_db)
    base = Path(__file__).resolve().parent.parent  # harness/
    logger.warning(
        "WHAT: usando memoria local legacy (harness/db/lancedb). "
        "WHY: no se encontró .swarmind_config.json con memory_root "
        "válido (primera instalación sin bootstrap). "
        "WHERE: memory_config.__post_init__; "
        "FIX: ejecuta `python scripts/setup_swarmind.py` o "
        "`bootstrap_memory()` para crear la memoria colectiva."
    )
    return str(base / "db" / "lancedb")


@dataclass
class MemoryConfig:
    """
    Configuración completa del sistema de memoria.

    Attributes:
        backend: Backend de almacenamiento.
        lancedb_path: Ruta a la base LanceDB.
        embedding_dim: Dimensión de vectores de embedding.
        allow_fallback: Permitir fallback a memoria si LanceDB no está.
        telemetry_level: Nivel de telemetría a registrar.
        kpi_collections: Conjunto de colecciones KPI activas.
        auto_create_collections: Crear colecciones automáticamente al iniciar.
        ruscadb_pool_capacity: Marcos del buffer pool de RuscaDB (>= 1). Un
            valor bajo provoca ``buffer pool lleno`` y pérdida de inserts.
    """

    backend: MemoryBackend = MemoryBackend.RUSCADB

    # Rutas
    lancedb_path: str = ""
    ruscadb_path: str = ""
    ruscadb_pool_capacity: int = 64

    # Embeddings
    embedding_dim: int = 384

    # Flags
    allow_fallback: bool = False
    telemetry_level: TelemetryLevel = TelemetryLevel.BASIC
    auto_create_collections: bool = True

    # Colecciones KPI activas (por defecto todas activas)
    kpi_collections: set[str] = field(
        default_factory=lambda: {
            "agent_performance",
            "skill_effectiveness",
            "telemetry_events",
            "session_kpis",
        }
    )

    def __post_init__(self) -> None:
        """Resuelve rutas por defecto si no se especificaron."""
        memory_root = _memory_root_from_config()
        # Resolver lancedb_path por defecto
        if not self.lancedb_path:
            self.lancedb_path = _resolve_lancedb_path(memory_root)
        # Resolver ruscadb_path por defecto con la MISMA prioridad que LanceDB:
        # una memoria central sin env vars no debe partir la base en silencio.
        if not self.ruscadb_path:
            configured = _ruscadb_path_from_config()
            if configured:
                self.ruscadb_path = configured


    def to_dict(self) -> dict:
        d = asdict(self)
        d["kpi_collections"] = list(d["kpi_collections"])
        d["backend"] = self.backend.value
        d["telemetry_level"] = self.telemetry_level.value
        return d

    @classmethod
    def from_dict(cls, d: dict) -> MemoryConfig:
        if "backend" in d:
            d["backend"] = MemoryBackend(d["backend"])
        if "telemetry_level" in d:
            d["telemetry_level"] = TelemetryLevel(d["telemetry_level"])
        if "kpi_collections" in d:
            d["kpi_collections"] = set(d["kpi_collections"])
        return cls(**d)

    @classmethod
    def from_env(cls) -> MemoryConfig:
        """Carga configuración desde variables de entorno."""
        return cls(
            backend=MemoryBackend(os.environ.get("MEMORY_BACKEND", "ruscadb")),
            lancedb_path=os.environ.get(_LANCEDB_PATH_ENV, ""),
            ruscadb_path=os.environ.get("RUSCADB_PATH", ""),
            ruscadb_pool_capacity=int(os.environ.get("RUSCADB_POOL_CAPACITY", "64") or 64),
            embedding_dim=int(os.environ.get("EMBEDDING_DIM", "384")),
            allow_fallback=os.environ.get("MEMORY_FALLBACK", "false").lower() == "true",
            telemetry_level=TelemetryLevel(os.environ.get("TELEMETRY_LEVEL", "basic")),
        )


# ---------------------------------------------------------------------------
# Memory config registry
# ---------------------------------------------------------------------------

_GLOBAL_CONFIG: MemoryConfig | None = None


def get_memory_config() -> MemoryConfig:
    """Obtiene la configuración global de memoria."""
    global _GLOBAL_CONFIG
    if _GLOBAL_CONFIG is None:
        _GLOBAL_CONFIG = MemoryConfig.from_env()
    return _GLOBAL_CONFIG


def set_memory_config(config: MemoryConfig) -> None:
    """Establece la configuración global de memoria."""
    global _GLOBAL_CONFIG
    _GLOBAL_CONFIG = config
    logger.info(
        "Memory config updated: backend=%s, lancedb=%s",
        config.backend.value,
        config.lancedb_path,
    )


def reset_memory_config() -> None:
    """Resetea la configuración global a valores de entorno."""
    global _GLOBAL_CONFIG
    _GLOBAL_CONFIG = None
    logger.info("Memory config reset to env defaults")
