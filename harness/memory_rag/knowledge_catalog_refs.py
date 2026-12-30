"""Verificacion de referencias ``local://DEV-SPACE`` del catalogo.

WHAT: detecta refs locales del seed que apuntan a archivos ausentes o que
escapan del root ``DEV-SPACE``.
WHERE: ``harness/memory_rag/knowledge_catalog_refs.py``; lo consume
``scripts/knowledge_catalog.py verify --check-local``.
"""

from __future__ import annotations

from collections.abc import Iterable
from pathlib import Path

LOCAL_DEV_SPACE_PREFIX = "local://DEV-SPACE/"


def _is_ref_valida(url: str, root: Path) -> bool:
    """True si la ref existe dentro del root y no intenta traversal."""
    rel = url[len(LOCAL_DEV_SPACE_PREFIX) :].split("#", 1)[0]
    if not rel or ".." in Path(rel).parts:
        return False
    candidate = (root / rel).resolve()
    return candidate.is_relative_to(root) and candidate.is_file()


def missing_local_refs(urls: Iterable[str], dev_space_root: Path) -> list[str]:
    """Lista las refs ``local://DEV-SPACE/...`` ausentes o invalidas.

    Args:
        urls: URLs del seed a comprobar.
        dev_space_root: Raiz local de ``DEV-SPACE``.

    Returns:
        URLs faltantes en el mismo orden de entrada; otras ``local://`` se
        ignoran porque no dependen de ``DEV-SPACE``.
    """
    root = dev_space_root.resolve()
    return [
        url
        for url in urls
        if url.startswith(LOCAL_DEV_SPACE_PREFIX) and not _is_ref_valida(url, root)
    ]
