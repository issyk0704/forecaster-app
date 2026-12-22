import io
import sys
import tarfile

import pytest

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
