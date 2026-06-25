"use client";

import { CheckCircle2, Clock3, HelpCircle, ShieldAlert, Wrench } from "lucide-react";

import { Badge } from "./ui/badge";
import { Card, CardContent, CardDescription, CardHeader, CardTitle } from "./ui/card";
import { ScrollArea } from "./ui/scroll-area";

const eventMeta = {
  called: { label: "Called", variant: "success", icon: CheckCircle2 },
  selected: { label: "Selected", variant: "info", icon: Wrench },
  requires_confirmation: { label: "Confirm", variant: "warning", icon: ShieldAlert },
  clarification: { label: "Needs info", variant: "warning", icon: HelpCircle },
  failed: { label: "Failed", variant: "danger", icon: ShieldAlert },
};

function formatArgs(args) {
  if (!args || Object.keys(args).length === 0) return "No arguments";
  return JSON.stringify(args, null, 2);
}

export default function ToolTimeline({ tools = [] }) {
  return (
    <Card className="flex min-h-[150px] flex-1 flex-col overflow-hidden">
      <CardHeader className="p-4 pb-3">
        <CardTitle className="flex items-center gap-2 text-base">
          <Wrench className="h-5 w-5 text-blue-600" />
          Tool timeline
        </CardTitle>
        <CardDescription className="leading-5">Selected tools, emitted calls, and confirmation state</CardDescription>
      </CardHeader>
      <CardContent className="min-h-0 flex-1 p-4 pt-0">
        <ScrollArea className="h-full min-h-0 pr-3">
          {tools.length === 0 ? (
            <div className="flex h-32 flex-col items-center justify-center rounded-lg border border-dashed border-slate-200 bg-slate-50 text-center">
              <Clock3 className="mb-2 h-5 w-5 text-slate-400" />
              <p className="text-sm font-medium text-slate-700">No tool calls yet</p>
              <p className="mt-1 max-w-56 text-[11px] text-slate-500">Tool events appear here after selection.</p>
            </div>
          ) : (
            <div className="space-y-3">
              {tools.map((tool) => {
                const meta = eventMeta[tool.status] || eventMeta.selected;
                const Icon = meta.icon;
                return (
                  <div key={tool.id} className="rounded-lg border border-slate-200 bg-white p-3 shadow-sm">
                    <div className="flex items-start justify-between gap-3">
                      <div className="min-w-0">
                        <div className="flex items-center gap-2">
                          <Icon className="h-4 w-4 shrink-0 text-slate-500" />
                          <div className="truncate font-mono text-sm font-medium text-slate-950">{tool.name}</div>
                        </div>
                        <div className="mt-1 text-xs text-slate-500">{tool.time}</div>
                      </div>
                      <Badge variant={meta.variant} className="shrink-0">
                        {meta.label}
                      </Badge>
                    </div>
                    <pre className="mt-3 max-h-28 overflow-auto rounded-md bg-slate-50 p-2 text-xs text-slate-600">
                      {formatArgs(tool.args)}
                    </pre>
                  </div>
                );
              })}
            </div>
          )}
        </ScrollArea>
      </CardContent>
    </Card>
  );
}
