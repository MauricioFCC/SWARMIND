#!/usr/bin/env python3
"""CLI para gestion de plugins."""
from __future__ import annotations

import argparse
import sys
from pathlib import Path

sys.path.insert(1, str(Path(__file__).resolve().parent.parent.parent))
from harness.plugins.registry import registry


def _build_parser() -> argparse.ArgumentParser:
    """Construye el parser CLI de gestion de plugins."""
    p = argparse.ArgumentParser(description="Tools CLI")
    sub = p.add_subparsers(dest="command")
    sub.add_parser("list", help="List tools")
    pi = sub.add_parser("info", help="Tool info")
    pi.add_argument("name")
    pr = sub.add_parser("run", help="Run tool")
    pr.add_argument("name")
    pr.add_argument("args", nargs="*")
    sub.add_parser("discover", help="Rediscover")
    return p


def _run_tool(name: str, raw_args: list[str]) -> None:
    """Ejecuta una herramienta del registro con argumentos clave=valor."""
    t = registry.get(name)
    if not t:
        print(f"Not found: {name}")
        return
    kwargs = {}
    for a in raw_args:
        if "=" in a:
            k, v = a.split("=", 1)
            kwargs[k] = v
    print(t.execute(**kwargs))


def main() -> None:
    """Punto de entrada CLI de gestion de plugins."""
    p = _build_parser()
    args = p.parse_args()
    if args.command == "list":
        for tool_info in registry.list_tools():
            print(f"  {tool_info['name']:<20} {tool_info['description'][:60]}")
    elif args.command == "info":
        tool = registry.get(args.name)
        if tool:
            print(f"Name: {tool.name}\nDesc: {tool.description}\nVersion: {tool.version}")
        else:
            print(f"Not found: {args.name}")
    elif args.command == "run":
        _run_tool(args.name, args.args)
    elif args.command == "discover":
        print(f"Discovered {registry.discover_all()} tools")
    else:
        p.print_help()


if __name__ == "__main__":
    main()
