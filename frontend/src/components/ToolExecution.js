"use client";

import { CheckCircle2, Clock3, HelpCircle, ShieldAlert, Wrench } from "lucide-react";

import { Badge } from "./ui/badge";
import { Card, CardContent, CardDescription, CardHeader, CardTitle } from "./ui/card";
import { ScrollArea } from "./ui/scroll-area";

const eventMeta = {
  called: { label: "Đã gọi", variant: "success", icon: CheckCircle2 },
  selected: { label: "Đã chọn", variant: "info", icon: Wrench },
  requires_confirmation: { label: "Chờ xác nhận", variant: "warning", icon: ShieldAlert },
  clarification: { label: "Cần bổ sung", variant: "warning", icon: HelpCircle },
  failed: { label: "Lỗi", variant: "danger", icon: ShieldAlert },
};

function formatArgs(args) {
  if (!args || Object.keys(args).length === 0) return "Không có tham số";
  return JSON.stringify(args, null, 2);
}

export default function ToolTimeline({ tools = [] }) {
  return (
    <Card className="min-h-[320px]">
      <CardHeader>
        <CardTitle className="flex items-center gap-2">
          <Wrench className="h-5 w-5 text-blue-600" />
          Tool timeline
        </CardTitle>
        <CardDescription>Tool được selector chọn, agent gọi, hoặc đang chờ xác nhận</CardDescription>
      </CardHeader>
      <CardContent>
        <ScrollArea className="h-[340px] pr-3">
          {tools.length === 0 ? (
            <div className="flex h-56 flex-col items-center justify-center rounded-lg border border-dashed border-slate-200 bg-slate-50 text-center">
              <Clock3 className="mb-3 h-6 w-6 text-slate-400" />
              <p className="text-sm font-medium text-slate-700">Chưa có tool-call</p>
              <p className="mt-1 max-w-56 text-xs text-slate-500">Khi agent chọn hoặc gọi tool, timeline sẽ hiển thị ở đây.</p>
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
                          <Icon className="h-4 w-4 text-slate-500" />
                          <div className="truncate font-mono text-sm font-medium text-slate-950">{tool.name}</div>
                        </div>
                        <div className="mt-1 text-xs text-slate-500">{tool.time}</div>
                      </div>
                      <Badge variant={meta.variant}>{meta.label}</Badge>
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
