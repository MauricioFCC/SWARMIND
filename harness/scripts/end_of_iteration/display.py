"""
Display — Helpers de visualización para reportes de iteración.

Extraído de __init__.py para reducir el monolito.
Incluye:
  - print_last_report()
  - show_iteration_history()
  - show_iteration_diff()
  - list_iteration_reports()

Patrón RECURSIVO: show_iteration_diff usa indexación recursiva
para navegar por la lista de reports.
"""
from __future__ import annotations

import json
import logging
from pathlib import Path
from typing import Any, cast

logger = logging.getLogger(__name__)

from .config import (
    HARNESS_ROOT,
    _bold,
    _err,
    _ok,
    _print_banner,
    _safe_print,
    _supports_unicode,
    _warn,
)

# ---------------------------------------------------------------------------
# Report persistence
# ---------------------------------------------------------------------------


def _get_reports_dir() -> Path:
    """Retorna el directorio de reportes de iteracion."""
    return HARNESS_ROOT / "db" / "iteration_reports"


def _get_last_report_path() -> Path | None:
    """Obtiene la ruta al reporte JSON mas reciente."""
    reports_dir = _get_reports_dir()
    if not reports_dir.exists():
        return None
    existing = sorted(reports_dir.glob("report_*.json"))
    return existing[-1] if existing else None


# ---------------------------------------------------------------------------
# List reports
# ---------------------------------------------------------------------------


def list_iteration_reports(limit: int = 10) -> list[dict[str, Any]]:
    """
    Lista los ultimos N reports de iteracion desde iteration_reports/.

    Returns:
        Lista de dicts con timestamp, status, bugs, tokens, commit.
        Cada dict incluye _file y _path con metadata del archivo.
    """
    reports_dir = _get_reports_dir()
    if not reports_dir.exists():
        return []

    reports: list[dict[str, Any]] = []
    all_files = sorted(reports_dir.glob("report_*.json"), reverse=True)
    if limit > 0:
        all_files = all_files[:limit]

    for f in all_files:
        try:
            data = json.loads(f.read_text(encoding="utf-8"))
            data["_file"] = f.name
            data["_path"] = str(f)
            reports.append(data)
        except (json.JSONDecodeError, OSError) as exc:
            logger.debug(
                "display: reporte %s ilegible, omitido: %s", f.name, exc
            )
            continue

    return reports


# ---------------------------------------------------------------------------
# Print last report
# ---------------------------------------------------------------------------


def print_last_report() -> None:
    """Imprime el ultimo reporte guardado en formato legible."""
    report_path = _get_last_report_path()
    if report_path is None:
        _safe_print(f"  {_warn('[WARN]')} No hay reportes de iteracion guardados.")
        return
    try:
        with open(report_path, "r", encoding="utf-8") as f:
            data = json.load(f)
    except Exception as exc:  # noqa: BLE001
        _safe_print(f"  {_err('[ERROR]')} No se pudo leer el reporte: {exc}")
        return

    _safe_print()
    _print_banner("ULTIMO REPORTE DE ITERACION", "\U0001F4CB")
    _safe_print(f"  Timestamp:    {data.get('timestamp', 'N/A')}")
    _safe_print(f"  Duracion:     {data.get('elapsed_seconds', 0):.2f}s")
    _safe_print(f"  Bugs:         {data.get('bugs_found', 0)} encontrados, "
          f"{data.get('bugs_fixed', 0)} fixed, {data.get('bugs_needs_review', 0)} needs review")
    _safe_print(f"  Seguridad:    {data.get('security_issues', 0)} issues, "
          f"{data.get('secrets_found', 0)} secrets")
    _safe_print(f"  Docs:         {data.get('docs_updated', 0)} updated, "
          f"{data.get('docs_stale', 0)} stale")
    tr = data.get('token_report', {}) or {}
    _safe_print(f"  Tokens in:    {tr.get('tokens_input_total', 0):,}")
    _safe_print(f"  Tokens out:   {tr.get('tokens_output_total', 0):,}")
    _safe_print(f"  Costo:        ${tr.get('costo_estimado_usd', 0):.2f}")
    files_changed = data.get('files_changed', []) or []
    _safe_print(f"  Archivos:     {len(files_changed)} cambiados")
    _safe_print(f"  Reporte:      {report_path}")


# ---------------------------------------------------------------------------
# Show iteration history
# ---------------------------------------------------------------------------


def _format_history_row(index: int, report: dict[str, Any]) -> str:
    """Formatea una fila del historial de iteraciones."""
    raw_ts = report.get("timestamp")
    fecha = raw_ts[:19] if isinstance(raw_ts, str) else "?"
    tc = report.get("bugs_critical", report.get("bugs_found", 0))
    tm = report.get("bugs_major", 0)
    tmn = report.get("bugs_minor", 0)
    if not tmn:
        tmn = max(0, report.get("bugs_found", 0) - tc - tm)
    bugs = f"{tc}C/{tm}M/{tmn}m"
    token_report = report.get("token_report") or {}
    if isinstance(token_report, dict):
        tin = token_report.get("tokens_input_total", 0)
        tout = token_report.get("tokens_output_total", 0)
    else:
        tin = report.get("token_input", 0)
        tout = report.get("token_output", 0)
    tokens = f"~{tin:,}in/~{tout:,}out"
    status = report.get("status", "ok")
    return f"  #{index:<3} {fecha:<22} {bugs:<22} {tokens:<24} {status:<10}"


def _print_history_header(
    limit: int, actual_limit: int | None, reports: list[dict[str, Any]], icon: str
) -> None:
    """Imprime el titulo del historial con conteo total si aplica."""
    if actual_limit is not None and len(reports) < len(list_iteration_reports(0)):
        total_reports = len(list_iteration_reports(0))
        _safe_print(
            f"\n  {_bold(f'{icon} Historial de Iteraciones (mostrando {len(reports)} de {total_reports})')}:"
        )
    else:
        _safe_print(f"\n  {_bold(f'{icon} Historial de Iteraciones ({len(reports)})')}:")


def _print_history_footer(limit: int, reports: list[dict[str, Any]]) -> None:
    """Imprime las notas finales de paginacion del historial."""
    if limit > 10 or limit == 0:
        _safe_print()
    elif len(reports) >= limit:
        _safe_print()
        _safe_print(f"  Usa {_bold('!iteration history --all')} para ver todas.")
    _safe_print(f"  Usa {_bold('!iteration diff --last')} para ver detalles de la ultima.")
    _safe_print(f"  Usa {_bold('!iteration diff --n 3')} para ver la iteracion #3.")


def show_iteration_history(limit: int = 10) -> None:
    """Muestra timeline de iteraciones en consola.

    Args:
        limit: Numero de iteraciones a mostrar. Usa 0 para mostrar todas.
    """
    icon = "" if not _supports_unicode() else "\U0001F4CB"
    sep = "=" if not _supports_unicode() else "\u2500"
    actual_limit = limit if limit > 0 else None
    reports = list_iteration_reports(max(0, limit))
    if not reports:
        _safe_print()
        _safe_print(f"  {_warn('[WARN]')} No hay reports de iteracion aun.")
        _safe_print(f"  Ejecuta: {_bold('!iteration end')}")
        return
    _print_history_header(limit, actual_limit, reports, icon)
    _safe_print(f"  {'#':<5} {'Fecha':<22} {'Bugs':<22} {'Tokens':<24} {'Estado':<10}")
    _safe_print(f"  {sep * 75}")
    for i, report in enumerate(reports, 1):
        _safe_print(_format_history_row(i, report))
    _print_history_footer(limit, reports)


# ---------------------------------------------------------------------------
# Show iteration diff
# ---------------------------------------------------------------------------


def _unicode_icon(icon: str) -> str:
    """Devuelve el icono solo si la terminal soporta Unicode."""
    return "" if not _supports_unicode() else icon


def _format_timestamp(raw: Any) -> str:
    """Formatea el timestamp del reporte (recorta ISO a 19 chars)."""
    return raw[:19] if isinstance(raw, str) else str(raw)


def _print_bug_hunting(r: dict[str, Any]) -> None:
    """Imprime la seccion de hallazgos de bugs del reporte."""
    tc = r.get("bugs_critical", 0)
    tm = r.get("bugs_major", 0)
    icon_bug = _unicode_icon("\U0001F50D")
    _safe_print(f"\n  {icon_bug:<4} Bug Hunting:")
    _safe_print(f"     Encontrados:  {r.get('bugs_found', 0)}")
    _safe_print(f"     Critical:     {_err(str(tc)) if tc else tc}")
    _safe_print(f"     Major:        {_warn(str(tm)) if tm else tm}")
    _safe_print(f"     Minor:        {r.get('bugs_minor', 0)}")
    _safe_print(f"     Auto-fixed:   {r.get('bugs_fixed', 0)}")
    _safe_print(f"     Needs review: {r.get('bugs_needs_review', 0)}")


def _print_security(r: dict[str, Any]) -> None:
    """Imprime la seccion de seguridad del reporte."""
    icon_sec = _unicode_icon("\U0001F6E1\uFE0F")
    secrets = r.get("secrets_found", 0)
    _safe_print(f"\n  {icon_sec:<4} Security:")
    _safe_print(f"     Issues:  {r.get('security_issues', 0)}")
    if secrets:
        _safe_print(f"     Secrets: {_err(str(secrets))}")
    else:
        _safe_print(f"     Secrets: {secrets}")


def _print_docs(r: dict[str, Any]) -> None:
    """Imprime la seccion de documentacion del reporte."""
    icon_docs = _unicode_icon("\U0001F4C4")
    _safe_print(f"\n  {icon_docs:<4} Docs:")
    _safe_print(f"     Updated: {r.get('docs_updated', 0)}")
    _safe_print(f"     Stale:   {r.get('docs_stale', 0)}")


def _token_fields(r: dict[str, Any]) -> tuple[Any, ...]:
    """Extrae los campos de tokens (formato nuevo o legacy)."""
    tr = r.get("token_report") or {}
    if isinstance(tr, dict):
        return (
            tr.get("tokens_input_total", 0), tr.get("tokens_output_total", 0),
            tr.get("costo_estimado_usd", 0), tr.get("tokens_ahorrados_por_routing", 0),
            tr.get("tokens_ahorrados_por_skills", 0),
            tr.get("tokens_ahorrados_por_hitl", 0), tr.get("eficiencia", {}),
        )
    return (
        r.get("token_input", 0), r.get("token_output", 0), r.get("costo_estimado", 0),
        r.get("routing_savings", 0), r.get("skills_savings", 0), 0, {},
    )


def _print_efficiency(eficiencia: dict[str, Any]) -> None:
    """Imprime la seccion de eficiencia coloreando porcentajes."""
    if not eficiencia:
        return
    _safe_print("     Eficiencia:")
    for k, v in eficiencia.items():
        display = v
        if isinstance(v, str) and '%' in v:
            try:
                pct = int(v.split('%')[0])
                display = _ok(v) if pct > 50 else _warn(v)
            except (ValueError, IndexError) as exc:
                logger.debug(
                    "display: porcentaje %r no parseable (%s); se muestra crudo", v, exc
                )
        _safe_print(f"       {k}: {display}")


def _print_token_report(r: dict[str, Any]) -> None:
    """Imprime la seccion de tokens y eficiencia del reporte."""
    tin, tout, cost, routing, skills_savings, hitl, eficiencia = _token_fields(r)
    icon_money = _unicode_icon("\U0001F4B0")
    _safe_print(f"\n  {icon_money:<4} Token Report:")
    _safe_print(f"     Input:  ~{tin:,} tokens")
    _safe_print(f"     Output: ~{tout:,} tokens")
    _safe_print(f"     Costo:  ${cost:.4f}")
    if routing:
        _safe_print(f"     Ahorro routing: {routing:,} tokens (~65%)")
    if skills_savings:
        _safe_print(f"     Ahorro skills:  {skills_savings:,} tokens (~60%)")
    if hitl:
        _safe_print(f"     Ahorro HITL:    {hitl:,} tokens")
    _print_efficiency(eficiencia)


def _print_commit(r: dict[str, Any]) -> None:
    """Imprime el commit sugerido si existe."""
    commit = r.get("commit_message_suggested", "") or ""
    if not commit:
        return
    icon_commit = _unicode_icon("\U0001F4DD")
    _safe_print(f"\n  {icon_commit:<4} Commit sugerido:")
    _safe_print(f"     {commit.split(chr(10))[0].strip()}")
    if len(commit) > 200:
        _safe_print("     ... (commit message truncated)")


def _print_files(r: dict[str, Any]) -> None:
    """Imprime la lista de archivos cambiados (max 10 + resumen)."""
    files = r.get("files_changed", []) or []
    if not files:
        return
    icon_files = _unicode_icon("\U0001F4C4")
    _safe_print(f"\n  {icon_files:<4} Archivos ({len(files)}):")
    for item in files[:10]:
        _safe_print(f"     {item}")
    if len(files) > 10:
        _safe_print(f"     ... y {len(files) - 10} mas")


def show_iteration_diff(n: int = 1) -> None:
    """Muestra el diff detallado de la iteracion N (1=ultima)."""
    reports = list_iteration_reports(n)
    if not reports:
        _safe_print()
        _safe_print(f"  {_warn('[WARN]')} No hay reports de iteracion.")
        _safe_print(f"  Ejecuta: {_bold('!iteration end')}")
        return
    r = reports[min(n - 1, len(reports) - 1)]
    icon_detail = _unicode_icon("\U0001F4CB")
    sep_double = "=" if not _supports_unicode() else "\u2550"
    timestamp = _format_timestamp(r.get("timestamp", "?"))
    _safe_print(f"\n  {_bold(f'{icon_detail} Detalle de Iteracion')}: {timestamp}")
    _safe_print(f"  {sep_double * 60}")
    _print_bug_hunting(r)
    _print_security(r)
    _print_docs(r)
    _print_token_report(r)
    icon_time = _unicode_icon("\u23F1\uFE0F")
    _safe_print(f"\n  {icon_time:<4} Duracion: {r.get('elapsed_seconds', 0):.2f}s")
    _print_commit(r)
    _print_files(r)
    icon_save = _unicode_icon("\U0001F4BE")
    _safe_print(f"\n  {icon_save:<4} Reporte: {r.get('_file', '?')}")


def get_last_report() -> dict[str, Any] | None:
    """Recupera el ultimo reporte de iteracion desde JSON."""
    report_path = _get_last_report_path()
    if report_path is None:
        _safe_print(f"  {_warn('[WARN]')} No hay reportes de iteracion guardados.")
        return None
    try:
        with open(report_path, "r", encoding="utf-8") as f:
            return cast(dict[str, Any], json.load(f))
    except Exception as exc:  # noqa: BLE001
        _safe_print(f"  Error al recuperar report: {exc}")
        return None
