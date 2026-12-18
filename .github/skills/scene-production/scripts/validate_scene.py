"""Compatibility entry point; canonical validator lives in scene-prodhtml."""
from pathlib import Path
import runpy

_target = Path(__file__).resolve().parents[2] / "scene-prodhtml" / "scripts" / "validate_scene.py"
if __name__ == "__main__":
    if not _target.is_file():
        raise SystemExit("Missing canonical validator: install scene-prodhtml alongside scene-production")
    runpy.run_path(str(_target), run_name="__main__")
else:
    # Preserve legacy import access to validate(), main(), and helper functions.
    globals().update({k: v for k, v in runpy.run_path(str(_target)).items() if not k.startswith("__")})
