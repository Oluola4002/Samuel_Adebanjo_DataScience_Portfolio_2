"""Root Vercel / local Flask entrypoint delegating to Capstone_Project_Course_Completion_Funnel_Analysis/app.py."""

from __future__ import annotations

import importlib.util
from pathlib import Path

_CAPSTONE_APP_PATH = (
    Path(__file__).resolve().parent
    / "Capstone_Project_Course_Completion_Funnel_Analysis"
    / "app.py"
)
_SPEC = importlib.util.spec_from_file_location("capstone_web_app", _CAPSTONE_APP_PATH)
assert _SPEC is not None and _SPEC.loader is not None
_MOD = importlib.util.module_from_spec(_SPEC)
_SPEC.loader.exec_module(_MOD)

app = _MOD.app

if __name__ == "__main__":
    app.run(host="127.0.0.1", port=5000, debug=False)
