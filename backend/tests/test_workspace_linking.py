"""Tests for workspace symlink linking in Paths and the threads router."""

import os
from unittest.mock import patch

import pytest
from fastapi import FastAPI
from fastapi.testclient import TestClient

from app.gateway.routers import threads
from deerflow.config.paths import Paths

# ── Paths.link_workspace ─────────────────────────────────────────────────


def test_link_workspace_creates_symlink(tmp_path):
    """Linking a valid directory creates a symlink at workspace_path."""
    paths = Paths(tmp_path)
    project = tmp_path / "my-project"
    project.mkdir()
    (project / "main.py").write_text("print('hello')")

    workspace = paths.link_workspace("t1", str(project))

    assert workspace.is_symlink()
    assert workspace.resolve() == project.resolve()
    # Files are accessible through the symlink.
    assert (workspace / "main.py").read_text() == "print('hello')"


def test_link_workspace_rejects_relative_path(tmp_path):
    paths = Paths(tmp_path)
    with pytest.raises(ValueError, match="absolute"):
        paths.link_workspace("t1", "relative/path")


def test_link_workspace_rejects_nonexistent_path(tmp_path):
    paths = Paths(tmp_path)
    with pytest.raises(ValueError, match="does not exist"):
        paths.link_workspace("t1", str(tmp_path / "nonexistent"))


def test_link_workspace_rejects_file_path(tmp_path):
    paths = Paths(tmp_path)
    file_path = tmp_path / "file.txt"
    file_path.write_text("not a directory")

    with pytest.raises(ValueError, match="not a directory"):
        paths.link_workspace("t1", str(file_path))


def test_link_workspace_backs_up_existing_directory(tmp_path):
    """Existing workspace dir is renamed to workspace.bak."""
    paths = Paths(tmp_path)
    thread_id = "t2"
    # Create a real workspace with some content.
    workspace = paths.sandbox_work_dir(thread_id)
    workspace.mkdir(parents=True)
    (workspace / "old-file.txt").write_text("old content")

    project = tmp_path / "project"
    project.mkdir()

    paths.link_workspace(thread_id, str(project))

    backup = workspace.with_name("workspace.bak")
    assert backup.exists()
    assert (backup / "old-file.txt").read_text() == "old content"
    assert workspace.is_symlink()


def test_link_workspace_replaces_existing_symlink(tmp_path):
    """Re-linking replaces the old symlink with a new one."""
    paths = Paths(tmp_path)
    project_a = tmp_path / "project-a"
    project_b = tmp_path / "project-b"
    project_a.mkdir()
    project_b.mkdir()

    paths.link_workspace("t3", str(project_a))
    assert paths.get_workspace_link("t3") == str(project_a.resolve())

    paths.link_workspace("t3", str(project_b))
    assert paths.get_workspace_link("t3") == str(project_b.resolve())


# ── Paths.get_workspace_link ─────────────────────────────────────────────


def test_get_workspace_link_returns_none_for_regular_dir(tmp_path):
    paths = Paths(tmp_path)
    workspace = paths.sandbox_work_dir("t4")
    workspace.mkdir(parents=True)

    assert paths.get_workspace_link("t4") is None


def test_get_workspace_link_returns_none_when_not_exists(tmp_path):
    paths = Paths(tmp_path)
    assert paths.get_workspace_link("nonexistent") is None


def test_get_workspace_link_returns_target(tmp_path):
    paths = Paths(tmp_path)
    project = tmp_path / "project"
    project.mkdir()
    paths.link_workspace("t5", str(project))

    assert paths.get_workspace_link("t5") == str(project.resolve())


# ── Paths.unlink_workspace ───────────────────────────────────────────────


def test_unlink_workspace_restores_from_backup(tmp_path):
    """Unlinking restores the backed-up workspace directory."""
    paths = Paths(tmp_path)
    thread_id = "t6"
    # Set up a workspace, then link → backup is created.
    workspace = paths.sandbox_work_dir(thread_id)
    workspace.mkdir(parents=True)
    (workspace / "original.txt").write_text("original")

    project = tmp_path / "linked-project"
    project.mkdir()
    paths.link_workspace(thread_id, str(project))
    assert workspace.is_symlink()

    paths.unlink_workspace(thread_id)

    assert not workspace.is_symlink()
    assert workspace.is_dir()
    assert (workspace / "original.txt").read_text() == "original"


def test_unlink_workspace_creates_empty_dir_when_no_backup(tmp_path):
    """Unlinking without a backup creates an empty directory."""
    paths = Paths(tmp_path)
    thread_id = "t7"
    workspace = paths.sandbox_work_dir(thread_id)
    workspace.parent.mkdir(parents=True, exist_ok=True)

    project = tmp_path / "project"
    project.mkdir()
    os.symlink(project, workspace)

    paths.unlink_workspace(thread_id)

    assert workspace.is_dir()
    assert not workspace.is_symlink()
    assert list(workspace.iterdir()) == []


def test_unlink_workspace_is_idempotent(tmp_path):
    """Unlinking when no symlink exists is a no-op."""
    paths = Paths(tmp_path)
    workspace = paths.sandbox_work_dir("t8")
    workspace.mkdir(parents=True)

    # Should not raise.
    paths.unlink_workspace("t8")
    assert workspace.is_dir()


# ── ensure_thread_dirs skips symlinks ────────────────────────────────────


def test_ensure_thread_dirs_skips_chmod_on_symlinked_workspace(tmp_path):
    """chmod(0o777) should NOT be called on a symlinked workspace."""
    paths = Paths(tmp_path)
    thread_id = "t9"
    project = tmp_path / "project"
    project.mkdir(mode=0o755)

    paths.link_workspace(thread_id, str(project))
    original_mode = project.stat().st_mode & 0o777

    # This should skip the symlinked workspace without changing permissions.
    paths.ensure_thread_dirs(thread_id)

    current_mode = project.stat().st_mode & 0o777
    assert current_mode == original_mode


# ── API Routes ───────────────────────────────────────────────────────────


@pytest.fixture()
def workspace_client(tmp_path):
    """FastAPI test client with patched Paths."""
    paths = Paths(tmp_path)
    app = FastAPI()
    app.include_router(threads.router)
    with patch("app.gateway.routers.threads.get_paths", return_value=paths):
        with TestClient(app) as client:
            yield client, paths, tmp_path


def test_put_workspace_links_directory(workspace_client):
    client, paths, tmp_path = workspace_client
    project = tmp_path / "my-app"
    project.mkdir()

    resp = client.put("/api/threads/rt1/workspace", json={"path": str(project)})

    assert resp.status_code == 200
    data = resp.json()
    assert data["success"] is True
    assert data["path"] == str(project)
    assert paths.sandbox_work_dir("rt1").is_symlink()


def test_put_workspace_returns_400_for_bad_path(workspace_client):
    client, _, tmp_path = workspace_client

    resp = client.put("/api/threads/rt2/workspace", json={"path": str(tmp_path / "nope")})

    assert resp.status_code == 400
    assert "does not exist" in resp.json()["detail"]


def test_get_workspace_returns_linked_path(workspace_client):
    client, _, tmp_path = workspace_client
    project = tmp_path / "proj"
    project.mkdir()
    client.put("/api/threads/rt3/workspace", json={"path": str(project)})

    resp = client.get("/api/threads/rt3/workspace")

    assert resp.status_code == 200
    data = resp.json()
    assert data["path"] == str(project.resolve())


def test_get_workspace_returns_null_when_not_linked(workspace_client):
    client, _, _ = workspace_client

    resp = client.get("/api/threads/rt4/workspace")

    assert resp.status_code == 200
    assert resp.json()["path"] is None


def test_delete_workspace_unlinks(workspace_client):
    client, paths, tmp_path = workspace_client
    project = tmp_path / "to-unlink"
    project.mkdir()
    client.put("/api/threads/rt5/workspace", json={"path": str(project)})

    resp = client.delete("/api/threads/rt5/workspace")

    assert resp.status_code == 200
    assert resp.json()["path"] is None
    assert not paths.sandbox_work_dir("rt5").is_symlink()


def test_delete_workspace_is_idempotent(workspace_client):
    client, _, _ = workspace_client

    resp = client.delete("/api/threads/rt6/workspace")

    assert resp.status_code == 200
    assert resp.json()["success"] is True
