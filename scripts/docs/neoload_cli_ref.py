"""Expose the neoload-cli commands to mkdocs-click.

neoload-cli loads its commands as plugins from neoload/commands/*.py, which
import each other as top-level modules ("from commands import ..."). This shim
puts the package folder on sys.path and re-exports one Click command per file,
under the file name (test_settings, logs_url, ...).
"""
import importlib
import os
import sys

import neoload

_folder = os.path.dirname(neoload.__file__)
sys.path.insert(0, _folder)

for _file in sorted(os.listdir(os.path.join(_folder, "commands"))):
    if _file.endswith(".py") and not _file.startswith("__"):
        _name = _file[:-3]
        globals()[_name] = importlib.import_module("commands." + _name).cli
