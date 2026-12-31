"""
Validador de skills al estandar agentskills.io (progressive disclosure L1).

Complementario a ``LazySkillLoader`` (que *carga* skills) y ``SkillMinifier``
(que los *comprime*): este modulo solo *valida* el frontmatter de ``SKILL.md``
contra la especificacion https://agentskills.io/specification.

Campos validados (nivel L1):
  - ``name`` (requerido): 1-64 chars, lowercase-hyphen, igual al dirname.
  - ``description`` (requerido): 1-1024 chars, con verbo accionable.
  - ``license`` (opcional recomendado): string.
  - ``compatibility`` (opcional recomendado): string o lista de strings.
  - ``metadata`` (opcional recomendado): mapa string -> string.
  - ``allowed-tools`` (opcional experimental): lista de strings.

El resultado de cada validacion es un :class:`SkillReport` inmutable con
errors y warnings separados: los errors invalidan el skill; los warnings
señalan mejoras recomendadas sin romper la validez.
"""
from __future__ import annotations

import logging
import re  # noqa: F401
from dataclasses import dataclass  # noqa: F401
from pathlib import Path
from typing import Any

import yaml

from .skill_frontmatter_report import _SkillFrontmatterReportMixin
from .skill_frontmatter_types import (
    ACTION_VERBS,
    FRONTMATTER_DELIM,
    MAX_DESCRIPTION_LEN,
    MAX_NAME_LEN,
    MIN_DESCRIPTION_LEN,
    OPTIONAL_SKILL_DIRS,
    SDO_PREFIX,
    SKILL_MD_FILENAME,
    SKILL_NAME_RE,
    SkillReport,
)

logger = logging.getLogger(__name__)

# ---------------------------------------------------------------------------
# Validador
# ---------------------------------------------------------------------------


class SkillFrontmatterValidator(_SkillFrontmatterReportMixin):
    """Valida archivos y directorios de skills contra agentskills.io L1.

    Uso:
        validator = SkillFrontmatterValidator()
        report = validator.validate_file("skills/mi-skill/SKILL.md")
        report = validator.validate_directory("skills/mi-skill")
        reports = validator.validate_all("skills")
    """

    # ------------------------------------------------------------------
    # API publica
    # ------------------------------------------------------------------

    def validate_file(self, skill_md_path: str | Path) -> SkillReport:
        """Valida un archivo SKILL.md contra el estandar agentskills.io L1.

        Args:
            skill_md_path: Ruta al archivo SKILL.md.

        Returns:
            SkillReport con errors/warnings (nunca lanza excepciones).
        """
        path = Path(skill_md_path)
        if not path.is_file():
            return self._report_failure("", path, "archivo_no_encontrado", f"no_existe_{path}")
        content = path.read_text(encoding="utf-8-sig")
        frontmatter, parse_error = self._parse_frontmatter(content, path)
        if parse_error is not None:
            return self._parse_error_report(path, parse_error)
        if frontmatter is None:
            return self._report_failure(path.parent.name, path, "frontmatter_invalido", "raiz_no_mapa")
        return self._validated_report(frontmatter, path)

    @staticmethod
    def _parse_error_report(path: Path, parse_error: str) -> SkillReport:
        """Construye un SkillReport invalido por error de frontmatter.

        Args:
            path: Ruta del archivo SKILL.md.
            parse_error: Mensaje WHAT+WHY+WHERE del parseo.

        Returns:
            SkillReport invalido con el error de parseo.
        """
        return SkillReport(
            skill_name=path.parent.name,
            path=str(path),
            valid=False,
            errors=(parse_error,),
            warnings=(),
            frontmatter=None,
        )

    def _validated_report(self, frontmatter: dict[str, Any], path: Path) -> SkillReport:
        """Valida el frontmatter y construye el SkillReport final.

        Args:
            frontmatter: Dict YAML parseado del frontmatter.
            path: Ruta del archivo SKILL.md.

        Returns:
            SkillReport con errors/warnings y validez calculada.
        """
        errors, warnings = self._validate_core(frontmatter, path.parent.name, path)
        return SkillReport(
            skill_name=str(frontmatter.get("name", path.parent.name)),
            path=str(path),
            valid=not errors,
            errors=tuple(errors),
            warnings=tuple(warnings),
            frontmatter=frontmatter,
        )

    def validate_directory(self, skill_dir: str | Path) -> SkillReport:
        """Valida el directorio de un skill (SKILL.md + estructura opcional).

        Args:
            skill_dir: Directorio que contiene SKILL.md.

        Returns:
            SkillReport con warnings por directorios opcionales ausentes.
        """
        directory = Path(skill_dir)
        skill_md = directory / SKILL_MD_FILENAME
        if not skill_md.is_file():
            return self._report_failure(
                directory.name,
                skill_md,
                "archivo_no_encontrado",
                f"falta_{SKILL_MD_FILENAME}",
                where="validate_directory",
            )
        report = self.validate_file(skill_md)
        if not report.valid:
            return report
        warnings = list(report.warnings) + self._missing_dir_warnings(directory, skill_md)
        return self._with_warnings(report, warnings)

    def _missing_dir_warnings(self, directory: Path, skill_md: Path) -> list[str]:
        """Genera warnings por directorios opcionales ausentes.

        Args:
            directory: Directorio del skill.
            skill_md: Ruta de SKILL.md para los mensajes.

        Returns:
            Lista de mensajes de warning.
        """
        warnings: list[str] = []
        for optional_dir in OPTIONAL_SKILL_DIRS:
            if not (directory / optional_dir).is_dir():
                warnings.append(
                    self._error_msg(
                        f"{optional_dir}_ausente",
                        "directorio_opcional",
                        skill_md,
                        where="validate_directory",
                    )
                )
        return warnings

    @staticmethod
    def _with_warnings(report: SkillReport, warnings: list[str]) -> SkillReport:
        """Copia un SkillReport reemplazando sus warnings.

        Args:
            report: Reporte base valido.
            warnings: Lista de warnings a conservar.

        Returns:
            Nuevo SkillReport con los warnings indicados.
        """
        return SkillReport(
            skill_name=report.skill_name,
            path=report.path,
            valid=report.valid,
            errors=report.errors,
            warnings=tuple(warnings),
            frontmatter=report.frontmatter,
        )

    def validate_all(self, skills_root: str | Path) -> tuple[SkillReport, ...]:
        """Valida todos los skills bajo ``skills_root/*/SKILL.md``.

        Args:
            skills_root: Directorio raiz que contiene los directorios de skills.

        Returns:
            Tupla de SkillReport ordenada por nombre de skill.
        """
        root = Path(skills_root)
        if not root.is_dir():
            return ()

        reports: list[SkillReport] = []
        for skill_dir in sorted(root.iterdir()):
            if skill_dir.is_dir() and (skill_dir / SKILL_MD_FILENAME).is_file():
                reports.append(self.validate_directory(skill_dir))
        return tuple(sorted(reports, key=lambda report: (report.skill_name, report.path)))

    # ------------------------------------------------------------------
    # Parseo de frontmatter
    # ------------------------------------------------------------------

    def _parse_frontmatter(self, content: str, path: Path) -> tuple[dict[str, Any] | None, str | None]:
        """Extrae y parsea el frontmatter YAML del contenido de SKILL.md.

        Args:
            content: Contenido completo del archivo.
            path: Ruta del archivo para los mensajes de error.
        Returns:
            Tupla (frontmatter, error): dict YAML y None, o (None, mensaje).
        """
        if not content.startswith(FRONTMATTER_DELIM):
            return None, self._error_msg("frontmatter_ausente", "sin_delimitador_frontmatter", path)

        parts = content.split(FRONTMATTER_DELIM, 2)
        if len(parts) < 3:
            return None, self._error_msg("frontmatter_invalido", "delimitador_final_ausente", path)

        yaml_text = parts[1].strip()
        if not yaml_text:
            return None, self._error_msg("frontmatter_ausente", "frontmatter_vacio", path)

        try:
            data = yaml.safe_load(yaml_text)
        except yaml.YAMLError as exc:
            logger.warning("YAML roto en %s: %s", path, exc)
            return None, self._error_msg("frontmatter_invalido", f"yaml_roto_en_{path}", path, detail=str(exc))

        if not isinstance(data, dict):
            return None, self._error_msg("frontmatter_invalido", f"raiz_no_mapa_{type(data).__name__}", path)
        return data, None

    # ------------------------------------------------------------------
    # Validacion de campos
    # ------------------------------------------------------------------

    def _validate_core(self, frontmatter: dict[str, Any], dirname: str, path: Path) -> tuple[list[str], list[str]]:
        """Valida todos los campos del frontmatter y retorna (errors, warnings).

        Args:
            frontmatter: Dict YAML parseado del frontmatter.
            dirname: Nombre del directorio padre del SKILL.md.
            path: Ruta del archivo para los mensajes.
        Returns:
            Tupla (errors, warnings) con los mensajes WHAT+WHY+WHERE.
        """
        errors: list[str] = []
        warnings: list[str] = []

        name = frontmatter.get("name")
        if not isinstance(name, str) or not name.strip():
            errors.append(self._error_msg("name_ausente", "name_requerido", path))
        else:
            name_errors, name_warnings = self._validate_name(name.strip(), dirname, path)
            errors.extend(name_errors)
            warnings.extend(name_warnings)

        desc_errors, desc_warnings = self._validate_description(frontmatter.get("description"), path)
        errors.extend(desc_errors)
        warnings.extend(desc_warnings)

        optional_errors, optional_warnings = self._validate_optional_fields(frontmatter, path)
        errors.extend(optional_errors)
        warnings.extend(optional_warnings)

        return errors, warnings

    def _validate_name(self, name: str, dirname: str, path: Path) -> tuple[list[str], list[str]]:
        """Valida el campo ``name`` contra la regex y el nombre del directorio.

        Args:
            name: Valor del campo name ya limpio.
            dirname: Nombre del directorio padre.
            path: Ruta del archivo para los mensajes.

        Returns:
            Tupla (errors, warnings) para el campo name.
        """
        errors: list[str] = []
        warnings: list[str] = []

        if len(name) > MAX_NAME_LEN or not SKILL_NAME_RE.match(name):
            errors.append(self._error_msg("name_invalido", f"name_no_matchea_regex_{name!r}", path))

        if name != dirname:
            if SKILL_NAME_RE.match(dirname):
                errors.append(
                    self._error_msg(
                        "name_no_coincide_con_directorio",
                        f"name={name}_dirname={dirname}",
                        path,
                    )
                )
            else:
                warnings.append(self._error_msg("directorio_nombre_no_estandar", f"dirname={dirname!r}", path))
        return errors, warnings

    def _validate_description(self, description: Any, path: Path) -> tuple[list[str], list[str]]:
        """Valida el campo ``description`` (requerido, 1-1024 chars, verbo).

        Args:
            description: Valor crudo del campo description.
            path: Ruta del archivo para los mensajes.

        Returns:
            Tupla (errors, warnings) para el campo description.
        """
        errors: list[str] = []
        warnings: list[str] = []
        if not isinstance(description, str) or not description.strip():
            errors.append(self._error_msg("description_ausente", "description_requerida", path))
            return errors, warnings
        desc = description.strip()
        self._check_description_length(desc, errors, warnings, path)
        if not self._has_sdo_prefix(desc):
            warnings.append(
                self._error_msg("description_sin_sdo", f"debe_empezar_con_{SDO_PREFIX!r}", path)
            )
        if not self._has_action_verb(desc):
            warnings.append(self._error_msg("description_sin_verbo", "sin_verbo_accionable", path))
        return errors, warnings

    def _check_description_length(
        self, desc: str, errors: list[str], warnings: list[str], path: Path
    ) -> None:
        """Valida longitud de ``description`` y agrega error o warning.

        Args:
            desc: Descripcion ya recortada.
            errors: Lista de errores mutable.
            warnings: Lista de warnings mutable.
            path: Ruta del archivo para los mensajes.
        """
        if len(desc) > MAX_DESCRIPTION_LEN:
            errors.append(
                self._error_msg(
                    "description_demasiado_larga",
                    f"len={len(desc)}_max={MAX_DESCRIPTION_LEN}",
                    path,
                )
            )
        elif len(desc) < MIN_DESCRIPTION_LEN:
            warnings.append(
                self._error_msg("description_corta", f"len={len(desc)}_min={MIN_DESCRIPTION_LEN}", path)
            )

    def _validate_optional_fields(self, frontmatter: dict[str, Any], path: Path) -> tuple[list[str], list[str]]:
        """Valida campos opcionales: license, compatibility, metadata, allowed-tools.

        Args:
            frontmatter: Dict YAML del frontmatter.
            path: Ruta del archivo para los mensajes.

        Returns:
            Tupla (errors, warnings) para los campos opcionales.
        """
        errors: list[str] = []
        warnings: list[str] = []
        if "license" not in frontmatter:
            warnings.append(self._error_msg("license_ausente", "campo_opcional_recomendado", path))
        self._validate_optional_compatibility(frontmatter, errors, warnings, path)
        self._validate_optional_metadata(frontmatter, errors, warnings, path)
        allowed = frontmatter.get("allowed-tools")
        if "allowed-tools" in frontmatter and not self._valid_allowed_tools(allowed):
            self._append_type_error(errors, "allowed_tools_tipo_invalido", allowed, path)
        return errors, warnings

    def _validate_optional_compatibility(
        self,
        frontmatter: dict[str, Any],
        errors: list[str],
        warnings: list[str],
        path: Path,
    ) -> None:
        """Valida ``compatibility`` (ausencia = warning, tipo invalido = error)."""
        if "compatibility" not in frontmatter:
            warnings.append(self._error_msg("compatibility_ausente", "campo_opcional_recomendado", path))
        elif not self._valid_compatibility(frontmatter["compatibility"]):
            self._append_type_error(
                errors, "compatibility_tipo_invalido", frontmatter["compatibility"], path
            )

    def _validate_optional_metadata(
        self,
        frontmatter: dict[str, Any],
        errors: list[str],
        warnings: list[str],
        path: Path,
    ) -> None:
        """Valida ``metadata`` y la presencia de ``version``."""
        if "metadata" in frontmatter and not isinstance(frontmatter["metadata"], dict):
            self._append_type_error(errors, "metadata_tipo_invalido", frontmatter["metadata"], path)
        elif not self._has_version(frontmatter):
            warnings.append(self._error_msg("version_ausente", "sin_version_en_metadata_ni_frontmatter", path))

    def _append_type_error(
        self, errors: list[str], what: str, value: Any, path: Path
    ) -> None:
        """Agrega un error de tipo invalido para un campo opcional."""
        errors.append(self._error_msg(what, f"tipo={type(value).__name__}", path))

    # ------------------------------------------------------------------
    # Helpers estaticos
    # ------------------------------------------------------------------

    @staticmethod
    def _has_sdo_prefix(text: str) -> bool:
        """True si la description empieza con el prefijo SDO "usar cuando".

        Args:
            text: Texto de la descripcion.

        Returns:
            True si la descripcion empieza (case-insensitive) con SDO_PREFIX.
        """
        return text.strip().lower().startswith(SDO_PREFIX)

    @staticmethod
    def _has_action_verb(text: str) -> bool:
        """True si el texto contiene algun verbo accionable de ACTION_VERBS.

        Args:
            text: Texto de la descripcion.

        Returns:
            True si algun verbo accionable aparece como subcadena.
        """
        lower = text.lower()
        return any(verb in lower for verb in ACTION_VERBS)

    @staticmethod
    def _valid_compatibility(value: Any) -> bool:
        """True si compatibility es string o lista de strings.

        Args:
            value: Valor crudo del campo compatibility.

        Returns:
            True si el tipo es aceptado por el estandar.
        """
        return isinstance(value, str) or (
            isinstance(value, list) and all(isinstance(item, str) for item in value)
        )

    @staticmethod
    def _valid_allowed_tools(value: Any) -> bool:
        """True si allowed-tools es una lista de strings.

        Args:
            value: Valor crudo del campo allowed-tools.

        Returns:
            True si es una lista de strings (experimental).
        """
        return isinstance(value, list) and all(isinstance(item, str) for item in value)

    @staticmethod
    def _has_version(frontmatter: dict[str, Any]) -> bool:
        """True si existe ``version`` en metadata o en el frontmatter raiz.

        Args:
            frontmatter: Dict YAML del frontmatter.

        Returns:
            True si hay version en metadata o en la raiz.
        """
        if "version" in frontmatter:
            return True
        metadata = frontmatter.get("metadata")
        return isinstance(metadata, dict) and "version" in metadata
