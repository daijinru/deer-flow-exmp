"use client";

import {
  FolderOpenIcon,
  FolderSyncIcon,
  LinkIcon,
  Loader2Icon,
  UnlinkIcon,
} from "lucide-react";
import { useCallback, useRef, useState } from "react";

import {
  PromptInputButton,
} from "@/components/ai-elements/prompt-input";
import { Button } from "@/components/ui/button";
import {
  DropdownMenu,
  DropdownMenuContent,
  DropdownMenuTrigger,
} from "@/components/ui/dropdown-menu";
import { Input } from "@/components/ui/input";
import { useI18n } from "@/core/i18n/hooks";
import { useWorkspace } from "@/core/workspace";
import { cn } from "@/lib/utils";

import { Tooltip } from "./tooltip";

export function WorkspaceButton({ threadId }: { threadId: string }) {
  const { t } = useI18n();
  const { workspace, link, unlink, isLinking, isUnlinking } =
    useWorkspace(threadId);
  const [open, setOpen] = useState(false);
  const [pathInput, setPathInput] = useState("");
  const [error, setError] = useState<string | null>(null);
  const inputRef = useRef<HTMLInputElement>(null);

  const isLinked = !!workspace?.path;
  const linkedPath = workspace?.path ?? null;

  const handleLink = useCallback(async () => {
    if (!pathInput.trim()) return;
    setError(null);
    try {
      await link(pathInput.trim());
      setPathInput("");
      setOpen(false);
    } catch (e) {
      setError(e instanceof Error ? e.message : t.inputBox.workspaceDirLinkFailed);
    }
  }, [link, pathInput, t]);

  const handleUnlink = useCallback(async () => {
    setError(null);
    try {
      await unlink();
      setOpen(false);
    } catch (e) {
      setError(e instanceof Error ? e.message : t.inputBox.workspaceDirLinkFailed);
    }
  }, [unlink, t]);

  const handleKeyDown = useCallback(
    (e: React.KeyboardEvent) => {
      if (e.key === "Enter") {
        e.preventDefault();
        void handleLink();
      }
    },
    [handleLink],
  );

  // Extract directory name from path for display
  const dirName = linkedPath ? linkedPath.split("/").filter(Boolean).pop() : null;

  return (
    <DropdownMenu open={open} onOpenChange={setOpen}>
      <Tooltip
        content={
          isLinked
            ? linkedPath
            : t.inputBox.workspaceDirTooltip
        }
      >
        <DropdownMenuTrigger asChild>
          <PromptInputButton className="gap-1! px-2!">
            {isLinked ? (
              <FolderSyncIcon className="size-3 text-emerald-500" />
            ) : (
              <FolderOpenIcon className="size-3" />
            )}
            {isLinked && dirName && (
              <span className="max-w-20 truncate text-xs font-normal text-emerald-600 dark:text-emerald-400">
                {dirName}
              </span>
            )}
          </PromptInputButton>
        </DropdownMenuTrigger>
      </Tooltip>

      <DropdownMenuContent
        align="start"
        className="w-80 p-3"
        onCloseAutoFocus={(e) => e.preventDefault()}
      >
        {/* Prevent DropdownMenu from closing on click inside */}
        <div
          onPointerDown={(e) => e.stopPropagation()}
          onClick={(e) => e.stopPropagation()}
          onKeyDown={(e) => e.stopPropagation()}
        >
          {isLinked ? (
            // ── Linked state ──
            <div className="flex flex-col gap-2">
              <div className="text-muted-foreground text-xs font-medium">
                {t.inputBox.workspaceDirLinked}
              </div>
              <div
                className="bg-muted/50 text-foreground break-all rounded-md px-2 py-1.5 text-xs font-mono"
                title={linkedPath ?? ""}
              >
                {linkedPath}
              </div>
              <Button
                variant="outline"
                size="sm"
                className="w-full"
                disabled={isUnlinking}
                onClick={() => void handleUnlink()}
              >
                {isUnlinking ? (
                  <Loader2Icon className="mr-1.5 size-3 animate-spin" />
                ) : (
                  <UnlinkIcon className="mr-1.5 size-3" />
                )}
                {t.inputBox.workspaceDirUnlink}
              </Button>
            </div>
          ) : (
            // ── Unlinked state ──
            <div className="flex flex-col gap-2">
              <div className="text-muted-foreground text-xs font-medium">
                {t.inputBox.workspaceDirTooltip}
              </div>
              <div className="flex items-center gap-1.5">
                <Input
                  ref={inputRef}
                  type="text"
                  className={cn(
                    "h-8 flex-1 font-mono text-xs",
                    error && "border-destructive",
                  )}
                  placeholder={t.inputBox.workspaceDirPlaceholder}
                  value={pathInput}
                  onChange={(e) => {
                    setPathInput(e.target.value);
                    setError(null);
                  }}
                  onKeyDown={handleKeyDown}
                  autoFocus
                />
                <Button
                  variant="default"
                  size="sm"
                  className="h-8 shrink-0"
                  disabled={!pathInput.trim() || isLinking}
                  onClick={() => void handleLink()}
                >
                  {isLinking ? (
                    <Loader2Icon className="mr-1 size-3 animate-spin" />
                  ) : (
                    <LinkIcon className="mr-1 size-3" />
                  )}
                  {t.inputBox.workspaceDirLink}
                </Button>
              </div>
              {error && (
                <div className="text-destructive text-xs">{error}</div>
              )}
            </div>
          )}
        </div>
      </DropdownMenuContent>
    </DropdownMenu>
  );
}
