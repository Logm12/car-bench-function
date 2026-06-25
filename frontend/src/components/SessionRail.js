"use client";

import { MessageSquarePlus, Pencil, Trash2 } from "lucide-react";

import { Badge } from "./ui/badge";
import { Button } from "./ui/button";
import { Card, CardContent, CardDescription, CardHeader, CardTitle } from "./ui/card";
import { Input } from "./ui/input";
import { ScrollArea } from "./ui/scroll-area";

function formatTime(value) {
  if (!value) return "";
  return new Date(value).toLocaleString([], { month: "short", day: "2-digit", hour: "2-digit", minute: "2-digit" });
}

export default function SessionRail({
  sessions,
  activeSessionId,
  isLoading,
  renameValue,
  onRenameValueChange,
  onCreate,
  onSelect,
  onRename,
  onDelete,
}) {
  return (
    <Card className="flex h-full min-h-[360px] flex-col overflow-hidden">
      <CardHeader className="space-y-3 p-4 pb-3">
        <div>
          <CardTitle className="text-sm uppercase tracking-wide text-slate-500">Sessions</CardTitle>
          <CardDescription className="mt-1 text-sm leading-5">Saved chats and tool timelines</CardDescription>
        </div>
        <Button onClick={onCreate} disabled={isLoading} className="w-full" type="button">
          <MessageSquarePlus className="h-4 w-4" />
          New session
        </Button>
      </CardHeader>
      <CardContent className="flex min-h-0 flex-1 flex-col space-y-3 p-4 pt-0">
        <div className="flex gap-2">
          <Input
            value={renameValue}
            onChange={(event) => onRenameValueChange(event.target.value)}
            placeholder="Rename session"
            disabled={!activeSessionId || isLoading}
          />
          <Button variant="outline" size="icon" onClick={onRename} disabled={!activeSessionId || !renameValue.trim() || isLoading} type="button">
            <Pencil className="h-4 w-4" />
          </Button>
        </div>

        <ScrollArea className="min-h-0 flex-1 pr-3">
          <div className="space-y-2">
            {sessions.length === 0 ? (
              <div className="rounded-lg border border-dashed border-slate-200 bg-slate-50 p-4 text-sm text-slate-500">
                No sessions yet.
              </div>
            ) : (
              sessions.map((session) => {
                const active = session.id === activeSessionId;
                return (
                  <div
                    key={session.id}
                    className={
                      active
                        ? "rounded-lg border border-blue-200 bg-blue-50 p-3"
                        : "rounded-lg border border-slate-200 bg-white p-3 transition-colors hover:bg-slate-50"
                    }
                  >
                    <div className="flex items-start gap-2">
                      <button type="button" onClick={() => onSelect(session.id)} className="min-w-0 flex-1 text-left">
                        <div className="truncate text-sm font-medium text-slate-950">{session.title}</div>
                        <div className="mt-1 text-xs text-slate-500">{formatTime(session.updated_at)}</div>
                        <div className="mt-2">
                          <Badge variant={active ? "info" : "secondary"}>{session.status}</Badge>
                        </div>
                      </button>
                      {active ? (
                        <Button
                          variant="ghost"
                          size="icon"
                          className="h-8 w-8 shrink-0 text-red-600 hover:text-red-700"
                          onClick={() => onDelete(session.id)}
                          disabled={isLoading}
                          type="button"
                        >
                          <Trash2 className="h-4 w-4" />
                        </Button>
                      ) : null}
                    </div>
                  </div>
                );
              })
            )}
          </div>
        </ScrollArea>
      </CardContent>
    </Card>
  );
}
