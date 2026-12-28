import io
import sys
import tarfile
from importlib import metadata
from pathlib import Path

import pytest
from packaging.requirements import Requirement
from packaging.utils import canonicalize_name

import launch


def ball(text):
    out = io.BytesIO()
    with tarfile.open(fileobj=out, mode="w:gz") as t:
        for name in ("streamlit_app.py", "src/forecaster/__init__.py"):
            info = tarfile.TarInfo(f"issyk0704-forecaster-x/{name}")
            info.size = len(text)
            t.addfile(info, io.BytesIO(text))
    return out.getvalue()


def github(sha, text=b"A = 1"):
    return lambda url, key, accept: sha.encode() if url.endswith("/commits/main") else ball(text)


def down(*_):
    raise OSError("no network")


def test_a_new_version_replaces_the_old_and_a_dead_github_keeps_it(tmp_path):
    first = launch.newest("k", tmp_path, github("a" * 40))
    assert launch.newest("k", tmp_path, down) == first
    second = launch.newest("k", tmp_path, github("b" * 40, b"A = 2"))
    assert second != first and (second / "streamlit_app.py").read_bytes() == b"A = 2"
    assert launch.newest("k", tmp_path, down) == second


def test_a_broken_download_is_never_used(tmp_path):
    first = launch.newest("k", tmp_path, github("a" * 40))
    broken = lambda url, key, accept: b"c" * 40 if url.endswith("main") else b"not a tarball"
    assert launch.newest("k", tmp_path, broken) == first
    with pytest.raises(Exception):
        launch.newest("k", tmp_path / "empty", down)


def test_the_new_code_is_loaded(tmp_path, monkeypatch):
    monkeypatch.setattr(sys, "path", list(sys.path))
    home = tmp_path / "forecaster-app"
    assert launch.use(launch.newest("k", home, github("a" * 40)))
    import forecaster
    assert forecaster.A == 1
    folder = launch.newest("k", home, github("b" * 40, b"A = 2"))
    assert launch.use(folder) and not launch.use(folder)
    import forecaster
    assert forecaster.A == 2
    assert sum(p.endswith("src") and "forecaster-app" in p for p in sys.path) == 1


def test_every_installed_package_has_a_fixed_version():
    online = {"sys_platform": "linux", "platform_system": "Linux", "os_name": "posix", "extra": ""}
    lines = Path(__file__).with_name("requirements.txt").read_text(encoding="utf-8").splitlines()
    listed = {canonicalize_name(line.split("==")[0]) for line in lines if line and not line.startswith("#")}
    for name in sorted(listed):
        needs = [Requirement(r) for r in metadata.requires(name) or []]
        brings = {canonicalize_name(r.name) for r in needs if r.marker is None or r.marker.evaluate(online)}
        assert brings <= listed, f"{name} also brings {sorted(brings - listed)}: add them to requirements.txt"
