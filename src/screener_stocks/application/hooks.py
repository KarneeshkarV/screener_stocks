from __future__ import annotations

from importlib import import_module
from pathlib import Path
from typing import Callable

import pandas as pd


def load_dataframe_hook(path: str, source_path: Path | None) -> Callable[[pd.DataFrame], pd.DataFrame]:
    if ":" not in path:
        raise ValueError(f"Hook must be module:function, got {path}")
    module_name, function_name = path.split(":", 1)
    if source_path:
        base = source_path.parent
        import sys

        if str(base) not in sys.path:
            sys.path.insert(0, str(base))
    module = import_module(module_name)
    function = getattr(module, function_name)
    return function
