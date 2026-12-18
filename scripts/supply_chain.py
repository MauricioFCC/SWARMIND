"""supply_chain.py — CLI de SBOM, manifiesto y attestation (SP-12).

Uso:
    python scripts/supply_chain.py --sbom sbom.json
    python scripts/supply_chain.py --manifest manifest.json --path harness/observability
    python scripts/supply_chain.py --verify manifest.json
    python scripts/supply_chain.py --check-binaries

Exit: 0 ok, 1 hallazgos, 2 uso/archivo invalido.

Spec: docs/specs/harness-evidence-suite.md.
"""

from __future__ import annotations

import argparse
import json
import sys
from collections.abc import Sequence
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]

# scripts/ no es paquete: garantizar imports del repo desde cualquier CWD.
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from harness.security.supply_chain import (
    build_manifest,
    build_sbom,
    forbidden_binaries,
    load_json,
    verify_manifest,
    verify_sbom,
    write_json,
)


def _run_sbom(root: Path, out: Path, as_json: bool) -> int:
    """Genera y valida el SBOM.

    Args:
        root: Raíz del repo.
        out: Archivo de salida.
        as_json: Imprimir JSON por stdout.

    Returns:
        Exit code 0/1/2.
    """
    try:
        sbom = build_sbom(root)
    except ValueError as exc:
        print(f"WHAT: SBOM no generado | WHY: {exc} | WHERE: --sbom")
        return 2
    errors = verify_sbom(sbom)
    if errors:
        print("SBOM invalido: " + "; ".join(errors))
        return 1
    write_json(sbom, out)
    print(json.dumps(sbom, indent=2, sort_keys=True) if as_json else f"SBOM escrito en {out}")
    return 0


def _run_manifest(root: Path, out: Path, paths: Sequence[str], as_json: bool) -> int:
    """Construye y guarda el manifiesto hasheado.

    Args:
        root: Raíz del repo.
        out: Archivo de salida.
        paths: Directorios a hashear.
        as_json: Imprimir JSON por stdout.

    Returns:
        Exit code 0/1/2.
    """
    try:
        manifest = build_manifest(root, paths)
    except ValueError as exc:
        print(f"WHAT: manifiesto no generado | WHY: {exc} | WHERE: --manifest")
        return 2
    write_json(manifest, out)
    summary = {"files": len(manifest["files"]), "digest": manifest["digest"]}
    print(json.dumps(summary, indent=2) if as_json else f"Manifiesto escrito en {out} ({summary['files']} archivos)")
    return 0


def _run_verify(root: Path, manifest_path: Path, as_json: bool) -> int:
    """Verifica un manifiesto contra el árbol actual.

    Args:
        root: Raíz del repo.
        manifest_path: Manifiesto JSON.
        as_json: Imprimir JSON por stdout.

    Returns:
        Exit code 0/1/2.
    """
    try:
        manifest = load_json(manifest_path)
    except ValueError as exc:
        print(exc)
        return 2
    issues = verify_manifest(root, manifest)
    if as_json:
        print(json.dumps({"ok": not issues, "issues": issues}, indent=2, ensure_ascii=False))
    elif issues:
        print("\n".join(f"- {issue}" for issue in issues))
    else:
        print("manifiesto OK")
    return 1 if issues else 0


def _run_binaries(root: Path, as_json: bool) -> int:
    """Busca binarios nativos prohibidos.

    Args:
        root: Raíz del repo.
        as_json: Imprimir JSON por stdout.

    Returns:
        Exit code 0/1.
    """
    found = forbidden_binaries(root)
    if as_json:
        print(json.dumps({"ok": not found, "binaries": list(found)}, indent=2, ensure_ascii=False))
    elif found:
        print("binarios nativos versionados: " + ", ".join(found))
    else:
        print("sin binarios nativos")
    return 1 if found else 0


def main(argv: Sequence[str] | None = None) -> int:
    """Punto de entrada de la CLI.

    Args:
        argv: Argumentos (None usa sys.argv).

    Returns:
        Exit code 0 ok, 1 hallazgos, 2 uso/archivo invalido.
    """
    parser = argparse.ArgumentParser(description="SBOM, manifiesto y attestation (SP-12)")
    parser.add_argument("--root", default=str(ROOT))
    parser.add_argument("--path", action="append", default=[], help="Directorio a hashear (repetible)")
    parser.add_argument("--json", action="store_true")
    group = parser.add_mutually_exclusive_group(required=True)
    group.add_argument("--sbom", metavar="FILE")
    group.add_argument("--manifest", metavar="FILE")
    group.add_argument("--verify", metavar="FILE")
    group.add_argument("--check-binaries", action="store_true")
    args = parser.parse_args(argv)
    root = Path(args.root)
    if not root.is_dir():
        print(f"WHAT: no existe {root} | WHY: raiz invalida | WHERE: --root")
        return 2
    if args.sbom:
        return _run_sbom(root, Path(args.sbom), args.json)
    if args.manifest:
        return _run_manifest(root, Path(args.manifest), args.path or ["harness"], args.json)
    if args.verify:
        return _run_verify(root, Path(args.verify), args.json)
    return _run_binaries(root, args.json)


if __name__ == "__main__":
    sys.exit(main())
