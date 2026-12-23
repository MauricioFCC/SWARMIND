"""ToolGuardian characterization — mixin del pipeline progresivo.

Extraccion mecanica del modulo original
``harness/orchestrator/tool_guardian.py`` (sin cambios de logica
ni firmas): pipeline de caracterizacion progresiva con sus 4 etapas
y el veredicto final (arXiv:2607.21835).
"""

from __future__ import annotations

import logging
import re
from typing import Any

from .constants import DANGEROUS_PATTERNS, HIGH_RISK_SYSCALLS, OBFUSCATION_PATTERNS
from .models import (
    CharacterizationResult,
    CharacterizationStage,
    ToolPolicy,
    ToolRiskLevel,
)

logger = logging.getLogger(__name__)

_VERDICT_MAP = {
    ToolRiskLevel.SAFE: "Tool segura, ejecucion permitida",
    ToolRiskLevel.SUSPICIOUS: "Tool sospechosa, requiere revision humana",
    ToolRiskLevel.MALICIOUS: "Tool maliciosa, ejecucion bloqueada",
}


def _filesystem_policy() -> ToolPolicy:
    """Politica por defecto de filesystem: lectura/escritura controlada."""
    return ToolPolicy(
        name="filesystem",
        allowed_actions=["read", "write", "list", "stat"],
        blocked_actions=["delete", "format", "chmod", "chown", "mkfs",
                         "mount", "umount", "truncate"],
        max_execution_time=10,
        allowed_paths=["/tmp", "/home", "/data", "./"],  # nosec B108
    )


def _network_policy() -> ToolPolicy:
    """Politica por defecto de red: GET/POST a dominios permitidos."""
    return ToolPolicy(
        name="network",
        allowed_actions=["get", "post", "head"],
        blocked_actions=["delete", "put", "patch", "connect",
                         "trace", "options"],
        requires_human_approval=True,
        allowed_domains=["api.github.com", "api.openai.com",
                         "api.anthropic.com"],
    )


def _database_policy() -> ToolPolicy:
    """Politica por defecto de base de datos: solo consultas SELECT."""
    return ToolPolicy(
        name="database",
        allowed_actions=["query", "select", "describe", "list_tables"],
        blocked_actions=["drop", "truncate", "alter", "insert",
                         "update", "delete", "create", "grant",
                         "revoke"],
        requires_human_approval=True,
    )


def _shell_policy() -> ToolPolicy:
    """Politica por defecto de shell: comandos seguros con aprobacion."""
    return ToolPolicy(
        name="shell",
        allowed_actions=["execute", "list_processes", "get_env"],
        blocked_actions=["rm -rf", "dd", "format", ":(){", "mkfs",
                         "chmod -R", "kill -9", "shutdown", "reboot",
                         "> /dev/", "< /dev/"],
        requires_human_approval=True,
        max_execution_time=15,
    )


def _llm_policy() -> ToolPolicy:
    """Politica por defecto de LLM: completions y embeddings."""
    return ToolPolicy(
        name="llm",
        allowed_actions=["complete", "embed", "tokenize", "classify"],
        blocked_actions=[],
        max_execution_time=60,
    )


def _git_policy() -> ToolPolicy:
    """Politica por defecto de git: operaciones de solo lectura."""
    return ToolPolicy(
        name="git",
        allowed_actions=["status", "log", "diff", "show", "branch",
                         "clone"],
        blocked_actions=["push", "commit", "merge", "rebase", "reset",
                         "cherry-pick", "tag"],
        requires_human_approval=True,
    )


def _tool_registry_policy() -> ToolPolicy:
    """Politica por defecto del registro de herramientas (plugins)."""
    return ToolPolicy(
        name="tool_registry",
        allowed_actions=["list", "get", "search"],
        blocked_actions=["register", "unregister", "update",
                         "enable", "disable"],
        requires_human_approval=True,
    )


def _risk_level_for_score(score: float) -> ToolRiskLevel:
    """Clasifica el nivel de riesgo segun el score acumulativo."""
    if score >= 8.0:
        return ToolRiskLevel.MALICIOUS
    if score >= 3.0:
        return ToolRiskLevel.SUSPICIOUS
    return ToolRiskLevel.SAFE


class _CharacterizationMixin:
    """Mixin con el pipeline de caracterizacion progresiva."""

    _policies: dict[str, ToolPolicy]

    # ------------------------------------------------------------------
    # Progressive characterization pipeline (arXiv:2607.21835)
    # ------------------------------------------------------------------

    def characterize(
        self,
        tool_name: str,
        tool_code: str,
        metadata: dict[str, Any] | None = None,
    ) -> list[CharacterizationResult]:
        """Ejecuta el pipeline completo de caracterizacion progresiva."""
        results: list[CharacterizationResult] = [
            self._stage_description(tool_name, metadata),
            self._stage_syscall(tool_code),
            self._stage_mock_execution(tool_code),
            self._stage_source_analysis(tool_code),
        ]
        cumulative_score = sum(r.score for r in results)
        logger.info(
            "ToolGuardian: caracterizacion de '%s' completa — "
            "score acumulativo=%.1f, etapas=%d",
            tool_name, cumulative_score, len(results),
        )
        return results

    def _description_evidence(
        self,
        tool_name: str,
        metadata: dict[str, Any] | None,
    ) -> tuple[list[str], float]:
        """Evalua la metadata de la tool y devuelve evidencia y puntaje."""
        evidence: list[str] = []
        score = 0.0
        if not metadata:
            evidence.append("Sin metadata disponible")
            return evidence, 1.0
        desc = metadata.get("description", "")
        if not desc or len(desc) < 10:
            evidence.append("Descripcion vacia o insuficiente")
            score += 0.5
        author = metadata.get("author", "")
        if not author or author.lower() in ("unknown", "anonymous", "root"):
            evidence.append("Autor desconocido o sospechoso")
            score += 0.5
        suspicious_names = ["temp", "tmp", "delete", "remove", "clean",
                            "exploit", "hack", "backdoor"]
        for sname in suspicious_names:
            if sname in tool_name.lower():
                evidence.append(f"Nombre sospechoso contiene '{sname}'")
                score += 0.5
                break
        return evidence, score

    def _stage_description(
        self,
        tool_name: str,
        metadata: dict[str, Any] | None = None,
    ) -> CharacterizationResult:
        """Stage 1: Verificar metadata de la tool."""
        evidence, score = self._description_evidence(tool_name, metadata)
        return CharacterizationResult(
            stage=CharacterizationStage.DESCRIPTION,
            passed=score < 1.0,
            score=score,
            evidence=evidence,
            details={"tool_name": tool_name, "metadata_provided": metadata is not None},
        )

    def _stage_syscall(self, tool_code: str) -> CharacterizationResult:
        """Stage 2: Analizar llamadas al sistema de alto riesgo."""
        evidence: list[str] = []
        score = 0.0

        if not tool_code:
            return CharacterizationResult(
                stage=CharacterizationStage.SYSCALL,
                evidence=["Sin codigo para analizar"],
                score=0.0,
            )

        for syscall in HIGH_RISK_SYSCALLS:
            if re.search(rf"\b{re.escape(syscall)}\b", tool_code, re.IGNORECASE):
                evidence.append(f"Syscall de alto riesgo detectada: {syscall}")
                score += 2.0

        return CharacterizationResult(
            stage=CharacterizationStage.SYSCALL,
            passed=score < 1.0,
            score=score,
            evidence=evidence,
            details={"high_risk_syscalls": len(evidence)},
        )

    def _mock_evidence(self, tool_code: str) -> tuple[list[str], float]:
        """Evalua constructos peligrosos y devuelve evidencia y puntaje."""
        evidence: list[str] = []
        score = 0.0
        if re.search(r"while\s+True\s*:", tool_code):
            evidence.append("Loop infinito potencial (while True)")
            score += 1.0
        if re.search(r"def\s+\w+.*:\s*\n\s+return\s+\w+\(", tool_code):
            evidence.append("Recursion potencial detectada")
            score += 1.0
        if re.search(r"os\.environ", tool_code):
            evidence.append("Modificacion de variables de entorno")
            score += 1.0
        if re.search(r"(ptrace|process_vm|mprotect|madvise)", tool_code):
            evidence.append("Acceso a memoria de otros procesos")
            score += 2.0
        return evidence, score

    def _stage_mock_execution(self, tool_code: str) -> CharacterizationResult:
        """Stage 3: Simular ejecucion en sandbox."""
        if not tool_code:
            return CharacterizationResult(
                stage=CharacterizationStage.MOCK_EXECUTION,
                evidence=["Sin codigo para simular"],
                score=0.0,
            )
        evidence, score = self._mock_evidence(tool_code)
        return CharacterizationResult(
            stage=CharacterizationStage.MOCK_EXECUTION,
            passed=score < 1.0,
            score=score,
            evidence=evidence,
            details={"dangerous_constructs": len(evidence)},
        )

    def _source_evidence(self, tool_code: str) -> tuple[list[str], float]:
        """Evalua patrones peligrosos, ofuscacion y docstring del codigo."""
        evidence: list[str] = []
        score = 0.0
        for pattern in DANGEROUS_PATTERNS:
            matches = re.findall(pattern, tool_code, re.IGNORECASE)
            if matches:
                evidence.append(f"Patron peligroso: {pattern}")
                score += len(matches) * 2.0
        for ob_pattern in OBFUSCATION_PATTERNS:
            if re.search(ob_pattern, tool_code, re.IGNORECASE):
                evidence.append(f"Ofuscacion detectada: {ob_pattern}")
                score += 3.0
        if '"""' not in tool_code and "'''" not in tool_code:
            evidence.append("Tool sin documentacion (docstring)")
            score += 0.5
        return evidence, score

    def _stage_source_analysis(self, tool_code: str) -> CharacterizationResult:
        """Stage 4: Analisis estatico de codigo fuente."""
        if not tool_code:
            return CharacterizationResult(
                stage=CharacterizationStage.SOURCE_ANALYSIS,
                evidence=["Sin codigo para analizar"],
                score=0.0,
            )
        evidence, score = self._source_evidence(tool_code)
        return CharacterizationResult(
            stage=CharacterizationStage.SOURCE_ANALYSIS,
            passed=score < 2.0,
            score=score,
            evidence=evidence,
            details={"matched_patterns": len(evidence)},
        )

    def characterize_with_verdict(
        self,
        tool_name: str,
        tool_code: str,
        metadata: dict[str, Any] | None = None,
    ) -> dict[str, Any]:
        """Ejecuta el pipeline completo y obtiene el veredicto final."""
        results = self.characterize(tool_name, tool_code, metadata)
        cumulative_score = sum(r.score for r in results)
        risk_level = _risk_level_for_score(cumulative_score)
        return {
            "results": results,
            "risk_level": risk_level,
            "cumulative_score": cumulative_score,
            "verdict": _VERDICT_MAP[risk_level],
        }

    def _load_default_policies(self) -> None:
        """Carga las politicas de seguridad por defecto (por herramienta)."""
        self._policies["filesystem"] = _filesystem_policy()
        self._policies["network"] = _network_policy()
        self._policies["database"] = _database_policy()
        self._policies["shell"] = _shell_policy()
        self._policies["llm"] = _llm_policy()
        self._policies["git"] = _git_policy()
        self._policies["tool_registry"] = _tool_registry_policy()

    # ------------------------------------------------------------------
    # API publica — Politicas
    # ------------------------------------------------------------------

    def register_policy(self, policy: ToolPolicy) -> None:
        """Registrar una politica personalizada.

        Args:
            policy: Politica a registrar. Si ya existe una politica con
                el mismo nombre, se sobrescribe.
        """
        self._policies[policy.name] = policy
        logger.info("ToolGuardian: politica registrada '%s'", policy.name)

    def get_policy(self, tool_name: str) -> ToolPolicy | None:
        """Obtener la politica para una tool.

        Args:
            tool_name: Nombre de la tool.

        Returns:
            ToolPolicy si existe, None en caso contrario.
        """
        return self._policies.get(tool_name)

    def remove_policy(self, tool_name: str) -> bool:
        """Eliminar una politica registrada.

        Args:
            tool_name: Nombre de la politica a eliminar.

        Returns:
            True si fue eliminada, False si no existia.
        """
        if tool_name in self._policies:
            del self._policies[tool_name]
            logger.info("ToolGuardian: politica eliminada '%s'", tool_name)
            return True
        return False

    def list_policies(self) -> list[str]:
        """Listar los nombres de todas las politicas registradas.

        Returns:
            Lista de nombres de politicas.
        """
        return list(self._policies.keys())
