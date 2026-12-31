"""Construccion de mensajes y reportes de ``SkillFrontmatterValidator``.

Submodulo de ``skill_frontmatter.py`` (SP-18): mixin con ``_error_msg`` y
``_report_failure`` para mantener la fachada por debajo de 450 lineas.
"""

from __future__ import annotations

from pathlib import Path

from .skill_frontmatter_types import SkillReport


class _SkillFrontmatterReportMixin:
    """Helpers de mensajes WHAT+WHY+WHERE y reportes de fallo."""

    def _error_msg(
        self,
        what: str,
        why: str,
        path: Path,
        where: str = "validate_file",
        detail: str | None = None,
    ) -> str:
        """Construye un mensaje de error legible con formato WHAT+WHY+WHERE.

        Args:
            what: Codigo corto de lo que fallo (ej. ``name_invalido``).
            why: Causa con contexto (ej. ``yaml_roto_en_<path>``).
            path: Ruta del archivo implicado.
            where: Metodo donde ocurrio (default ``validate_file``).
            detail: Detalle adicional opcional (ej. excepcion YAML).

        Returns:
            Mensaje listo para almacenar en errors/warnings.
        """
        message = f"SkillFrontmatterValidator.{where} | WHAT={what} | WHY={why} | WHERE={where}"
        if detail is not None:
            message += f" | detalle={detail}"
        return message

    def _report_failure(
        self,
        skill_name: str,
        path: Path,
        what: str,
        why: str,
        where: str = "validate_file",
    ) -> SkillReport:
        """Crea un SkillReport de fallo con un unico error WHAT+WHY+WHERE.

        Args:
            skill_name: Nombre del skill (puede estar vacio si no se conoce).
            path: Ruta del archivo implicado.
            what: Codigo corto de lo que fallo.
            why: Causa con contexto.
            where: Metodo donde ocurrio.

        Returns:
            SkillReport con valid=False y un unico error.
        """
        return SkillReport(
            skill_name=skill_name,
            path=str(path),
            valid=False,
            errors=(self._error_msg(what, why, path, where=where),),
            warnings=(),
            frontmatter=None,
        )
