"""
CLI Common — Funcionalidad compartida entre run.py y delegate.py.

Extrae lógica duplicada de ambos entrypoints en un solo lugar,
aplicando el patrón DRY. Incluye:
  - setup_logging()
  - parse_message() — parsing de @rol y !comandos
  - load_vector_store()
  - print_banner()
  - ANSI helpers
  - First-run detection

REFACTOR: Elimina ~150 líneas de código duplicado entre run.py y delegate.py.
"""
from __future__ import annotations

import logging
import re
import sys
from datetime import UTC, datetime
from pathlib import Path
from typing import Any

logger = logging.getLogger(__name__)

# ---------------------------------------------------------------------------
# Logging
# ---------------------------------------------------------------------------

def setup_logging(level: int = logging.INFO) -> logging.Logger:
    """
    Configura logging estructurado (JSON) para todos los entrypoints.
    
    Usa el módulo observability/logging.py que proporciona:
    - Formato JSON estructurado
    - Correlation IDs para trazabilidad
    - RED metrics (Rate, Errors, Duration)
    
    Si el módulo no está disponible, fallback a basicConfig tradicional.
    """
    try:
        from harness.observability.logging import setup_structured_logging
        setup_structured_logging(level)
    except ImportError:
        logging.basicConfig(level=level, format="%(message)s")
    return logging.getLogger(__name__)


# ---------------------------------------------------------------------------
# Paths
# ---------------------------------------------------------------------------

def get_harness_root() -> Path:
    """Retorna la ruta absoluta a harness/."""
    return Path(__file__).resolve().parent


def get_project_root() -> Path:
    """Retorna la ruta absoluta a la raíz del proyecto."""
    return get_harness_root().parent


# ---------------------------------------------------------------------------
# ANSI helpers
# ---------------------------------------------------------------------------

_RED = "\033[91m"
_GREEN = "\033[92m"
_YELLOW = "\033[93m"
_CYAN = "\033[96m"
_BOLD = "\033[1m"
_RESET = "\033[0m"


def _ok(msg: str) -> str:
    return f"{_GREEN}{msg}{_RESET}"


def _warn(msg: str) -> str:
    return f"{_YELLOW}{msg}{_RESET}"


def _err(msg: str) -> str:
    return f"{_RED}{msg}{_RESET}"


def _bold(msg: str) -> str:
    return f"{_BOLD}{msg}{_RESET}"


def _cyan(msg: str) -> str:
    return f"{_CYAN}{msg}{_RESET}"


def _safe_print(*args, **kwargs) -> None:
    """Print con fallback Unicode: reemplaza caracteres no imprimibles."""
    try:
        print(*args, **kwargs)
    except UnicodeEncodeError:
        safe_args = []
        for arg in args:
            if isinstance(arg, str):
                arg = (arg.replace("\u2014", "--").replace("\u2013", "-")
                       .replace("\u2500", "-").replace("\u2502", "|")
                       .replace("\u2018", "'").replace("\u2019", "'")
                       .replace("\u201c", '"').replace("\u201d", '"')
                       .replace("\u2026", "...").replace("\u00a0", " "))
            safe_args.append(arg)
        print(*safe_args, **kwargs)


# ---------------------------------------------------------------------------
# Message parsing
# ---------------------------------------------------------------------------

def parse_message(task: str) -> tuple[str | None, str]:
    """
    Parsea un mensaje extrayendo @rol: y !comandos.
    
    AHORA CON AUTO-DETECCIÓN: si no hay @ explícito, detecta el rol
    automáticamente por el contenido del mensaje usando los roles universales:
      - @builder: implementación (Rust, Go, Python, Web, Mobile, Trading, Infra)
      - @scientist: investigación, papers, AI/ML, patrones
      - @guardian: calidad, seguridad, riesgo, docs, operaciones
      - @evolve: auto-mejora del sistema
      - @coordinator: default (analiza y delega)

    Args:
        task: Texto de entrada (e.g., "@builder: haz X", "!iteration end", o "implementa una API en Rust")

    Returns:
        Tuple de (rol detectado o None para !comandos, texto limpio)
    """
    # !comandos retornan (None, texto original)
    if task.startswith("!"):
        return None, task

    explicit = _parse_explicit_role(task)
    if explicit is not None:
        return explicit

    return _auto_detect_role(task), task.strip()


def _parse_explicit_role(task: str) -> tuple[str | None, str] | None:
    """Extrae ``@rol: texto`` o ``@rol texto`` de la tarea.

    Args:
        task: Texto de entrada del usuario.

    Returns:
        Tuple ``(rol, texto)`` si hay mención explícita; ``None`` si no.
    """
    # @rol: texto — ruteo explícito (backward compatible)
    match = re.match(r"@(\w[\w-]*)\s*:\s*(.*)", task.strip())
    if match:
        return match.group(1), match.group(2).strip()

    # @rol texto (sin dos puntos)
    match = re.match(r"@(\w[\w-]*)\s+(.*)", task.strip())
    if match:
        return match.group(1), match.group(2).strip()
    return None


def _auto_detect_role(task: str) -> str:
    """Detecta el rol por contenido delegando en ``DelegationEngine``.

    Args:
        task: Texto de la tarea sin mención explícita.

    Returns:
        Nombre del rol detectado o ``"coordinator"`` como fallback.
    """
    # Auto-detección: sin @, detectar rol por contenido
    # Delegamos a DelegationEngine.auto_route()
    try:
        from harness.orchestrator.delegation_engine import DelegationEngine
        engine = DelegationEngine()
        return engine.auto_route(task)
    except Exception as _exc:  # noqa: BLE001
        logger.warning("cli_common: %s", _exc)

    # Fallback: coordinator como default
    return "coordinator"


def format_task_with_role(role: str, task: str) -> str:
    """Formatea tarea con @rol: prefix."""
    return f"@{role}: {task}"


# ---------------------------------------------------------------------------
# Vector Store loading
# ---------------------------------------------------------------------------

def load_vector_store(db_path: str | None = None) -> Any:
    """
    Carga el vector store LanceDB, con manejo de errores claro.

    Args:
        db_path: Ruta opcional a la base de datos

    Returns:
        Instancia de LanceVectorStore

    Raises:
        ImportError: Si LanceDB no está instalado
        RuntimeError: Si no se puede conectar
    """
    from harness.memory_rag.lance_vector_store import LanceVectorStore

    kwargs = {}
    if db_path:
        kwargs["db_path"] = db_path

    store = LanceVectorStore(**kwargs)
    return store


# ---------------------------------------------------------------------------
# First-run onboarding
# ---------------------------------------------------------------------------

def check_first_run(harness_root: Path) -> bool:
    """Detecta si es primera ejecución y guía al usuario en la configuración."""
    marker_file = harness_root / ".harness_initialized"
    if marker_file.exists():
        return False

    logger.info("=" * 60)
    logger.info("  Swarmind Harness -- Primera ejecucion detectada")
    logger.info("=" * 60)
    logger.info("")

    project_name = _prompt_project_name()
    tech_stack = _prompt_tech_stack()
    domain = _prompt_domain()
    _configure_project(project_name, tech_stack, domain)
    _run_init_script(harness_root)
    _prompt_and_run_rag_ingest()

    # Paso 7: Crear marker
    marker_file.write_text(f"initialized: {datetime.now(UTC).isoformat()}\nproject: {project_name}\n")
    logger.info("")
    logger.info("  Harness configurado. Listo para usar!")
    logger.info("")
    return True


def _read_input(prompt: str) -> str:
    """Lee una linea de entrada sin romper ante EOF/Ctrl+C.

    Args:
        prompt: Texto del prompt mostrado al usuario.

    Returns:
        Linea limpia (``strip``) o string vacio si se cancela.
    """
    try:
        return input(prompt).strip()
    except (EOFError, KeyboardInterrupt):
        return ""


def _prompt_project_name() -> str:
    """Solicita el nombre del proyecto con default ``mi-proyecto``.

    Returns:
        Nombre elegido por el usuario o ``"mi-proyecto"``.
    """
    project_name = _read_input("  1. Nombre del proyecto [default: mi-proyecto]: ")
    return project_name or "mi-proyecto"


def _prompt_tech_stack() -> str:
    """Muestra el menu de stacks y devuelve el nombre canonico elegido.

    Returns:
        Stack tecnologico seleccionado (default ``"Python"``).
    """
    print("\n  2. Stack tecnologico:")
    print("     a) Python")
    print("     b) Rust")
    print("     c) Go")
    print("     d) Node/TypeScript")
    print("     e) Otro")
    stack = _read_input("     Selecciona tu stack [a]: ").lower() or "a"
    stack_map = {"a": "Python", "b": "Rust", "c": "Go", "d": "Node/TypeScript", "e": "Otro"}
    return stack_map.get(stack, "Python")


def _prompt_domain() -> str:
    """Muestra el menu de dominios y devuelve el dominio canonico elegido.

    Returns:
        Dominio seleccionado (default ``"web"``).
    """
    print("\n  3. Dominio del proyecto:")
    print("     a) Web")
    print("     b) Trading")
    print("     c) CLI/Herramienta")
    print("     d) API/Microservicio")
    print("     e) Otro")
    dom = _read_input("     Selecciona el dominio [a]: ").lower() or "a"
    dom_map = {"a": "web", "b": "trading", "c": "cli", "d": "api", "e": "otro"}
    return dom_map.get(dom, "web")


def _configure_project(project_name: str, tech_stack: str, domain: str) -> None:
    """Actualiza ``project_config.yaml`` y carga skills de dominio.

    Args:
        project_name: Nombre del proyecto elegido.
        tech_stack: Stack tecnologico canonico.
        domain: Dominio canonico del proyecto.
    """
    config_path = get_project_root() / ".opencode" / "config" / "project_config.yaml"
    if not config_path.exists():
        return
    config_content = config_path.read_text(encoding="utf-8")
    config_content = config_content.replace('PROJECT_NAME: ""', f'PROJECT_NAME: "{project_name}"')
    config_content = config_content.replace('DOMAIN: ""', f'DOMAIN: "{domain}"')
    config_content = config_content.replace('TECH_STACK: ""', f'TECH_STACK: "{tech_stack}"')
    config_path.write_text(config_content, encoding="utf-8")
    logger.info("  project_config.yaml actualizado: %s (%s, %s)", project_name, tech_stack, domain)
    try:
        from harness.scripts.init import _load_domain_skills
        _load_domain_skills()
    except Exception as exc:  # noqa: BLE001
        logger.info("  (No se pudo cargar skill de dominio: %s)", exc)


def _run_init_script(harness_root: Path) -> None:
    """Ejecuta ``scripts/init.py`` para completar la configuracion inicial.

    Args:
        harness_root: Ruta absoluta a ``harness/``.
    """
    logger.info("")
    logger.info("  Ejecutando init.py para completar la configuracion...")
    import subprocess as _subprocess
    cmd = [sys.executable, str(harness_root / "scripts" / "init.py")]
    _subprocess.run(cmd, cwd=get_project_root(), check=False)


def _prompt_and_run_rag_ingest() -> None:
    """Pregunta al usuario si desea ingerir el codigo y ejecuta el ingest."""
    logger.info("")
    rag = _read_input("  Ingerir codigo fuente ahora? [y/N]: ").lower()
    if rag != "y":
        return
    logger.info("  Ingestando codigo fuente...")
    try:
        import time as _t

        from harness.memory_rag.doc_ingester import ingest_project_directory
        _start = _t.time()
        _stats = ingest_project_directory(str(get_project_root()))
        _elapsed = _t.time() - _start
        logger.info(
            "  RAG ingest: %d archivos, %d chunks en %.1fs",
            _stats.get("files_processed", 0),
            _stats.get("chunks_inserted", 0),
            _elapsed,
        )
    except Exception as exc:  # noqa: BLE001
        logger.info("  (RAG ingest difiere: %s)", exc)


# ---------------------------------------------------------------------------
# Banner
# ---------------------------------------------------------------------------

def print_banner(title: str, harness_root: Path | None = None) -> None:
    """Muestra banner del harness."""
    _safe_print(f"  {_bold(title)}")
    _safe_print(f"  {'=' * 60}")
