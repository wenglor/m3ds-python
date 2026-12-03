"""Poetry custom build script: regenerate the typed command mixin before packaging.

Runs before Poetry collects package files. Purely additive (writes the generated
command file, never deletes/mutates anything else), so it is safe to run directly
against the working tree — which is what `poetry build` / `poetry install` does.

Loads the command table via file paths + package stubs (see generate_commands),
so it never imports PyM3DS's package __init__ (which needs the native DLL) nor
numpy (absent in the isolated PEP 517 build environment).
"""
import importlib.util
import sys
from pathlib import Path


def _load_module(mod_name, mod_path):
    spec = importlib.util.spec_from_file_location(mod_name, mod_path)
    mod = importlib.util.module_from_spec(spec)
    sys.modules[mod_name] = mod
    spec.loader.exec_module(mod)
    return mod


def build(setup_kwargs):
    root = Path(__file__).parent.parent
    tools_dir = Path(__file__).parent

    generate_commands = _load_module("generate_commands", tools_dir / "generate_commands.py")
    generate_commands.main(root / "PyM3DS")


if __name__ == "__main__":
    build({})