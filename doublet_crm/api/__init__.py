from pathlib import Path

_legacy_api = Path(__file__).resolve().parent.parent / "api.py"
exec(compile(_legacy_api.read_text(encoding="utf-8"), str(_legacy_api), "exec"), globals())
