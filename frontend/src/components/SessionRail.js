"use client";

import { Edit, Search, Trash2, LayoutGrid, Compass, Sparkles, MessageSquare } from "lucide-react";
import { Button } from "./ui/button";
import { ScrollArea } from "./ui/scroll-area";
import { Input } from "./ui/input";

function formatTime(value) {
  if (!value) return "";
  return new Date(value).toLocaleDateString([], { month: "short", day: "numeric" });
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
    <div className="flex h-full w-full flex-col bg-[#f9f9f9] text-slate-800">
      <div className="flex items-center justify-between px-3 py-3 mt-2">
        <Button onClick={onCreate} disabled={isLoading} variant="ghost" className="flex-1 justify-start gap-2 bg-white px-3 shadow-sm hover:bg-slate-50 text-sm font-medium h-10 rounded-xl border border-slate-200/60">
           <Edit className="h-4 w-4" />
           New chat
        </Button>
      </div>

      <div className="px-3 py-2">
         <div className="flex flex-col gap-0.5">
           <Button variant="ghost" className="justify-start gap-3 px-3 py-2 text-sm text-slate-700 h-9 font-normal hover:bg-slate-200/50"><Search className="h-4 w-4" /> Search chats</Button>
           <Button variant="ghost" className="justify-start gap-3 px-3 py-2 text-sm text-slate-700 h-9 font-normal hover:bg-slate-200/50"><LayoutGrid className="h-4 w-4" /> Apps</Button>
           <Button variant="ghost" className="justify-start gap-3 px-3 py-2 text-sm text-slate-700 h-9 font-normal hover:bg-slate-200/50"><Compass className="h-4 w-4" /> Explore</Button>
           <Button variant="ghost" className="justify-start gap-3 px-3 py-2 text-sm text-slate-700 h-9 font-normal hover:bg-slate-200/50"><Sparkles className="h-4 w-4" /> Deep research</Button>
         </div>
      </div>

      <div className="mt-4 px-4 text-xs font-semibold text-slate-500">
         Projects
      </div>

      <ScrollArea className="flex-1 px-3 mt-2">
        <div className="space-y-0.5">
          {sessions.length === 0 ? (
            <div className="p-3 text-sm text-slate-500">No sessions yet.</div>
          ) : (
            sessions.map((session) => {
              const active = session.id === activeSessionId;
              return (
                <div key={session.id} className="flex flex-col">
                  <div
                    className={`group relative flex items-center justify-between rounded-lg px-3 py-2 text-sm transition-colors ${
                      active ? "bg-slate-200/50 font-medium" : "font-normal text-slate-700 hover:bg-slate-200/50"
                    }`}
                  >
                    <button type="button" onClick={() => onSelect(session.id)} className="flex-1 truncate text-left flex items-center gap-2">
                      <MessageSquare className="h-3.5 w-3.5 opacity-70" />
                      {session.title || "Untitled"}
                    </button>
                    {active && (
                      <div className="flex gap-1">
                        <Button variant="ghost" size="icon" onClick={() => onDelete(session.id)} className="h-6 w-6 text-red-600 hover:text-red-700 hover:bg-red-50" type="button">
                          <Trash2 className="h-3 w-3" />
                        </Button>
                      </div>
                    )}
                  </div>
                  {active && (
                     <div className="flex gap-2 px-2 py-1 mt-1 mb-2">
                       <Input
                         value={renameValue}
                         onChange={(event) => onRenameValueChange(event.target.value)}
                         placeholder="Rename..."
                         disabled={isLoading}
                         className="h-7 text-xs bg-white"
                       />
                       <Button variant="outline" size="icon" onClick={onRename} disabled={!renameValue.trim() || isLoading} type="button" className="h-7 w-7 bg-white">
                         <Edit className="h-3 w-3" />
                       </Button>
                     </div>
                  )}
                </div>
              );
            })
          )}
        </div>
      </ScrollArea>

      <div className="mt-auto p-3 border-t border-slate-200/50">
         <div className="flex items-center gap-3 rounded-xl hover:bg-slate-200/50 p-2 cursor-pointer transition-colors">
            <div className="flex h-8 w-8 items-center justify-center rounded-full bg-blue-600 text-white font-bold text-xs">
              U
            </div>
            <div className="flex flex-col">
              <span className="text-sm font-semibold">User Account</span>
              <span className="text-xs text-slate-500">Business</span>
            </div>
         </div>
      </div>
    </div>
  );
}
