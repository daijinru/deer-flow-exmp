import logging

from fastapi import APIRouter, HTTPException
from pydantic import BaseModel

from deerflow.config.paths import Paths, get_paths

logger = logging.getLogger(__name__)
router = APIRouter(prefix="/api/threads", tags=["threads"])


class ThreadDeleteResponse(BaseModel):
    """Response model for thread cleanup."""

    success: bool
    message: str


class WorkspaceLinkRequest(BaseModel):
    """Request model for workspace linking."""

    path: str


class WorkspaceLinkResponse(BaseModel):
    """Response model for workspace link operations."""

    success: bool
    path: str | None
    message: str


def _delete_thread_data(thread_id: str, paths: Paths | None = None) -> ThreadDeleteResponse:
    """Delete local persisted filesystem data for a thread."""
    path_manager = paths or get_paths()
    try:
        path_manager.delete_thread_dir(thread_id)
    except ValueError as exc:
        raise HTTPException(status_code=422, detail=str(exc)) from exc
    except Exception as exc:
        logger.exception("Failed to delete thread data for %s", thread_id)
        raise HTTPException(status_code=500, detail="Failed to delete local thread data.") from exc

    logger.info("Deleted local thread data for %s", thread_id)
    return ThreadDeleteResponse(success=True, message=f"Deleted local thread data for {thread_id}")


@router.delete("/{thread_id}", response_model=ThreadDeleteResponse)
async def delete_thread_data(thread_id: str) -> ThreadDeleteResponse:
    """Delete local persisted filesystem data for a thread.

    This endpoint only cleans DeerFlow-managed thread directories. LangGraph
    thread state deletion remains handled by the LangGraph API.
    """
    return _delete_thread_data(thread_id)


@router.put("/{thread_id}/workspace", response_model=WorkspaceLinkResponse)
async def link_workspace(thread_id: str, body: WorkspaceLinkRequest) -> WorkspaceLinkResponse:
    """Link a thread's workspace to a local project directory.

    Creates a symlink from the thread's workspace directory to the specified
    local path, allowing the agent to read and write files in the user's
    project directory via ``/mnt/user-data/workspace/``.
    """
    path_manager = get_paths()
    try:
        path_manager.link_workspace(thread_id, body.path)
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc
    except Exception as exc:
        logger.exception("Failed to link workspace for thread %s", thread_id)
        raise HTTPException(status_code=500, detail="Failed to link workspace.") from exc

    return WorkspaceLinkResponse(
        success=True,
        path=body.path,
        message=f"Workspace linked to {body.path}",
    )


@router.get("/{thread_id}/workspace", response_model=WorkspaceLinkResponse)
async def get_workspace(thread_id: str) -> WorkspaceLinkResponse:
    """Get the current workspace link status for a thread."""
    path_manager = get_paths()
    try:
        link_target = path_manager.get_workspace_link(thread_id)
    except ValueError as exc:
        raise HTTPException(status_code=422, detail=str(exc)) from exc

    if link_target:
        return WorkspaceLinkResponse(
            success=True,
            path=link_target,
            message="Workspace is linked",
        )
    return WorkspaceLinkResponse(
        success=True,
        path=None,
        message="No workspace linked",
    )


@router.delete("/{thread_id}/workspace", response_model=WorkspaceLinkResponse)
async def unlink_workspace(thread_id: str) -> WorkspaceLinkResponse:
    """Remove the workspace symlink and restore a regular directory."""
    path_manager = get_paths()
    try:
        path_manager.unlink_workspace(thread_id)
    except ValueError as exc:
        raise HTTPException(status_code=422, detail=str(exc)) from exc
    except Exception as exc:
        logger.exception("Failed to unlink workspace for thread %s", thread_id)
        raise HTTPException(status_code=500, detail="Failed to unlink workspace.") from exc

    return WorkspaceLinkResponse(
        success=True,
        path=None,
        message="Workspace unlinked",
    )
