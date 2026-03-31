/**
 * React hooks for workspace linking
 */

import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";

import {
  getWorkspace,
  linkWorkspace,
  unlinkWorkspace,
  type WorkspaceInfo,
} from "./api";

/**
 * Hook to manage workspace linking for a thread.
 *
 * Returns the current workspace state plus link/unlink mutations.
 */
export function useWorkspace(threadId: string) {
  const queryClient = useQueryClient();

  const query = useQuery<WorkspaceInfo>({
    queryKey: ["workspace", threadId],
    queryFn: () => getWorkspace(threadId),
    enabled: !!threadId,
  });

  const linkMutation = useMutation<WorkspaceInfo, Error, string>({
    mutationFn: (path: string) => linkWorkspace(threadId, path),
    onSuccess: (data) => {
      queryClient.setQueryData(["workspace", threadId], data);
    },
  });

  const unlinkMutation = useMutation<WorkspaceInfo, Error>({
    mutationFn: () => unlinkWorkspace(threadId),
    onSuccess: (data) => {
      queryClient.setQueryData(["workspace", threadId], data);
    },
  });

  return {
    /** Current workspace info (path may be null if not linked) */
    workspace: query.data ?? null,
    /** Whether the workspace query is loading */
    isLoading: query.isLoading,
    /** Link workspace to a local directory */
    link: linkMutation.mutateAsync,
    /** Whether a link operation is in progress */
    isLinking: linkMutation.isPending,
    /** Unlink workspace */
    unlink: unlinkMutation.mutateAsync,
    /** Whether an unlink operation is in progress */
    isUnlinking: unlinkMutation.isPending,
  };
}
