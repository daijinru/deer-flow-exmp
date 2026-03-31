/**
 * API functions for workspace linking
 */

import { getBackendBaseURL } from "../config";

export interface WorkspaceInfo {
  success: boolean;
  path: string | null;
  message: string;
}

async function readErrorDetail(
  response: Response,
  fallback: string,
): Promise<string> {
  const error = await response.json().catch(() => ({ detail: fallback }));
  return error.detail ?? fallback;
}

/**
 * Link a thread's workspace to a local project directory
 */
export async function linkWorkspace(
  threadId: string,
  path: string,
): Promise<WorkspaceInfo> {
  const response = await fetch(
    `${getBackendBaseURL()}/api/threads/${threadId}/workspace`,
    {
      method: "PUT",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ path }),
    },
  );

  if (!response.ok) {
    throw new Error(
      await readErrorDetail(response, "Failed to link workspace"),
    );
  }

  return response.json();
}

/**
 * Get the current workspace link status for a thread
 */
export async function getWorkspace(
  threadId: string,
): Promise<WorkspaceInfo> {
  const response = await fetch(
    `${getBackendBaseURL()}/api/threads/${threadId}/workspace`,
  );

  if (!response.ok) {
    throw new Error(
      await readErrorDetail(response, "Failed to get workspace status"),
    );
  }

  return response.json();
}

/**
 * Unlink the workspace for a thread
 */
export async function unlinkWorkspace(
  threadId: string,
): Promise<WorkspaceInfo> {
  const response = await fetch(
    `${getBackendBaseURL()}/api/threads/${threadId}/workspace`,
    {
      method: "DELETE",
    },
  );

  if (!response.ok) {
    throw new Error(
      await readErrorDetail(response, "Failed to unlink workspace"),
    );
  }

  return response.json();
}
