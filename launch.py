"""Fetches the app's private code and data with a read-only key, and keeps the last good copy if GitHub is down."""

from __future__ import annotations

import io
import shutil
import sys
import tarfile
import tempfile
from pathlib import Path

REPO = "https://api.github.com/repos/issyk0704/forecaster"
HOME = Path(tempfile.gettempdir()) / "forecaster-app"


def _get(url: str, key: str, accept: str) -> bytes:
    import requests

    answer = requests.get(url, headers={"Authorization": f"Bearer {key}", "Accept": accept}, timeout=60)
    answer.raise_for_status()
    return answer.content


def newest(key: str, home: Path = HOME, get=_get) -> Path:
    """The folder of the newest version. A version is only used once it is whole on disk."""
    done = sorted((p for p in home.glob("v-*") if (p / "streamlit_app.py").exists()), key=lambda p: p.stat().st_mtime)
    try:
        sha = get(f"{REPO}/commits/main", key, "application/vnd.github.sha").decode().strip()
        folder = home / f"v-{sha[:12]}"
        if folder in done:
            return folder
        part = home / f"part-{sha[:12]}"
        shutil.rmtree(part, ignore_errors=True)
        part.mkdir(parents=True)
        with tarfile.open(fileobj=io.BytesIO(get(f"{REPO}/tarball/{sha}", key, "application/vnd.github+json"))) as t:
            t.extractall(part, filter="data")
        next(p for p in part.iterdir() if p.is_dir()).rename(folder)
        shutil.rmtree(part, ignore_errors=True)
        for old in done[:-1]:                                   # keep one earlier version for pages still open
            shutil.rmtree(old, ignore_errors=True)
        return folder
    except Exception as problem:                                # noqa: BLE001 - an older copy still works
        if not done:
            raise
        print(f"Using the last copy: {type(problem).__name__}")
        return done[-1]


def use(folder: Path) -> bool:
    """Point Python at this version. True if it replaced another one, whose modules are dropped."""
    source = str(folder / "src")
    if sys.path and sys.path[0] == source:
        return False
    sys.path[:] = [source] + [p for p in sys.path if "forecaster-app" not in p or not p.endswith("src")]
    for name in [n for n in sys.modules if n.split(".")[0] == "forecaster"]:
        del sys.modules[name]
    return True
