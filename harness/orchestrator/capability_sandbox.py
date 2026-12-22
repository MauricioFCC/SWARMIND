"""capability_sandbox.py — capacidades declaradas por tarea (SP-04).

WHAT: gate de capacidades a nivel de política: cada tarea declara qué rutas
puede leer/escribir, qué comandos puede ejecutar, si tiene red y qué
variables de entorno ve. Deny-by-default y auditoría de cada decisión.

WHY: `hitl_guard` filtra por patrones regex; no limita el alcance real de
una tarea. Este módulo acota el radio de acción antes de ejecutar.

WHERE: research ``docs/research/frontier-2026-12-18-harness-evidence.md``;
spec ``docs/specs/harness-evidence-suite.md``.

Límite honesto (SMP10): es aislamiento de POLÍTICA en proceso, no un sandbox
de SO (job objects/WSL2). El lanzamiento aislado a nivel de kernel queda como
adaptador externo.

Complejidad: O(1) por acción (O(|rutas|) para containment de path).
"""

from __future__ import annotations

import logging
from collections.abc import Callable
from dataclasses import dataclass
from pathlib import Path
from typing import Literal

#: Tipos de acción controlados por capacidades.
ActionKind = Literal["read", "write", "exec", "network", "env"]

logger = logging.getLogger(__name__)

#: Metacaracteres de shell prohibidos en comandos permitidos.
_SHELL_META = (";", "|", "&", "$", "`", ">", "<", "\n", "\r")


@dataclass(frozen=True)
class TaskCapabilities:
    """Capacidades declaradas para una tarea.

    Args:
        read_paths: Raíces relativas (o absolutas dentro de ``root``) legibles.
        write_paths: Raíces escribibles.
        allowed_commands: Binarios/comandos permitidos (por nombre base).
        allowed_env: Variables de entorno visibles.
        network: Si la tarea puede abrir conexiones salientes.
        max_runtime_s: Tiempo máximo declarado (>0).
    """

    read_paths: tuple[str, ...] = ()
    write_paths: tuple[str, ...] = ()
    allowed_commands: tuple[str, ...] = ()
    allowed_env: tuple[str, ...] = ()
    network: bool = False
    max_runtime_s: float = 30.0

    def __post_init__(self) -> None:
        """Valida el tiempo máximo."""
        if self.max_runtime_s <= 0:
            raise ValueError("max_runtime_s debe ser > 0")


@dataclass(frozen=True)
class Action:
    """Acción comprobada contra las capacidades.

    Args:
        kind: Tipo de acción.
        target: Ruta, comando, host o variable de entorno.
    """

    kind: ActionKind
    target: str


@dataclass(frozen=True)
class CapabilityDecision:
    """Decisión de capacidad.

    Args:
        allowed: True si la acción está dentro de las capacidades.
        reason: WHAT+WHY+WHERE cuando se deniega; vacío si se permite.
        action: Acción evaluada.
    """

    allowed: bool
    reason: str
    action: Action


class CapabilitySandbox:
    """Gate deny-by-default de capacidades con journal de auditoría."""

    def __init__(self, capabilities: TaskCapabilities, root: Path | None = None) -> None:
        """Inicializa el sandbox de política.

        Args:
            capabilities: Capacidades concedidas a la tarea.
            root: Directorio base para resolver rutas relativas.
        """
        self._caps = capabilities
        self._root = (root or Path.cwd()).resolve()
        self._log: list[CapabilityDecision] = []

    @property
    def audit_log(self) -> tuple[CapabilityDecision, ...]:
        """Decisiones evaluadas en orden.

        Returns:
            Tupla inmutable de decisiones.
        """
        return tuple(self._log)

    def _within(self, target: str, roots: tuple[str, ...]) -> bool:
        """Comprueba que ``target`` cae dentro de alguna raíz permitida.

        Args:
            target: Ruta relativa o absoluta.
            roots: Raíces permitidas.

        Returns:
            True si está contenida y no vacía.
        """
        if not target.strip() or not roots:
            return False
        candidate = Path(target)
        resolved = candidate.resolve() if candidate.is_absolute() else (self._root / candidate).resolve()
        for rel_root in roots:
            allowed_root = (self._root / rel_root).resolve()
            try:
                resolved.relative_to(allowed_root)
            except ValueError as exc:
                logger.debug(
                    "capability_sandbox: %s fuera de %s (%s); se prueba otra raiz",
                    resolved,
                    allowed_root,
                    exc,
                )
                continue
            return True
        return False

    def _check_path(self, action: Action) -> CapabilityDecision:
        """Valida acciones de lectura/escritura.

        Args:
            action: Acción de path.

        Returns:
            Decisión de capacidad.
        """
        roots = self._caps.read_paths if action.kind == "read" else self._caps.write_paths
        if self._within(action.target, roots):
            return CapabilityDecision(True, "", action)
        return CapabilityDecision(
            False,
            f"WHAT: {action.kind} denegado sobre {action.target!r} | "
            f"WHY: fuera de capacidades {roots!r} | WHERE: CapabilitySandbox._check_path",
            action,
        )

    def _check_exec(self, action: Action) -> CapabilityDecision:
        """Valida comandos contra allowlist sin metacaracteres.

        Args:
            action: Acción exec.

        Returns:
            Decisión de capacidad.
        """
        command = action.target.strip()
        if not command or any(meta in command for meta in _SHELL_META):
            return CapabilityDecision(
                False,
                "WHAT: exec denegado | WHY: comando vacio o con metacaracteres | WHERE: _check_exec",
                action,
            )
        allowed = {Path(item).name for item in self._caps.allowed_commands}
        if Path(command.split()[0]).name in allowed:
            return CapabilityDecision(True, "", action)
        return CapabilityDecision(
            False,
            f"WHAT: exec denegado {command!r} | WHY: no esta en allowlist | WHERE: _check_exec",
            action,
        )

    def _check_network(self, action: Action) -> CapabilityDecision:
        """Valida acceso de red.

        Args:
            action: Acción network.

        Returns:
            Decisión de capacidad.
        """
        if self._caps.network and action.target.strip():
            return CapabilityDecision(True, "", action)
        return CapabilityDecision(
            False,
            f"WHAT: red denegada a {action.target!r} | WHY: network=false | WHERE: _check_network",
            action,
        )

    def _check_env(self, action: Action) -> CapabilityDecision:
        """Valida lectura de variable de entorno.

        Args:
            action: Acción env.

        Returns:
            Decisión de capacidad.
        """
        if action.target in self._caps.allowed_env:
            return CapabilityDecision(True, "", action)
        return CapabilityDecision(
            False,
            f"WHAT: env denegado {action.target!r} | WHY: no listado en allowed_env | WHERE: _check_env",
            action,
        )

    def check(self, action: Action) -> CapabilityDecision:
        """Evalúa una acción, la audita y devuelve la decisión.

        Args:
            action: Acción a evaluar.

        Returns:
            ``CapabilityDecision`` registrada en el journal.
        """
        handlers: dict[str, Callable[[Action], CapabilityDecision]] = {
            "read": self._check_path,
            "write": self._check_path,
            "exec": self._check_exec,
            "network": self._check_network,
            "env": self._check_env,
        }
        handler = handlers.get(action.kind)
        decision = (
            handler(action)
            if handler is not None
            else CapabilityDecision(False, f"WHAT: accion desconocida {action.kind!r}", action)
        )
        self._log.append(decision)
        return decision

    def enforce(self, action: Action) -> None:
        """Deniega con ``PermissionError`` si la acción no está permitida.

        Args:
            action: Acción a ejecutar.

        Raises:
            PermissionError: Si la capacidad no cubre la acción.
        """
        decision = self.check(action)
        if not decision.allowed:
            raise PermissionError(decision.reason)


__all__ = [
    "Action",
    "ActionKind",
    "CapabilityDecision",
    "CapabilitySandbox",
    "TaskCapabilities",
]
