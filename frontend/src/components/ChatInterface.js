"use client";

import { useEffect, useRef, useState } from "react";
import {
  Bot,
  Bug,
  Check,
  ChevronRight,
  ChevronDown,
  CircleAlert,
  Loader2,
  MessageSquareText,
  Send,
  ShieldCheck,
  UserRound,
  X,
  CheckCircle2,
  Wrench,
  ShieldAlert,
  HelpCircle,
} from "lucide-react";

import { resumeToolCall, sendMessage } from "../lib/agentApi";
import { Badge } from "./ui/badge";
import { Button } from "./ui/button";
import {
  Dialog,
  DialogContent,
  DialogDescription,
  DialogFooter,
  DialogHeader,
  DialogTitle,
} from "./ui/dialog";
import { ScrollArea } from "./ui/scroll-area";
import { Separator } from "./ui/separator";
import {
  Sheet,
  SheetContent,
  SheetDescription,
  SheetHeader,
  SheetTitle,
} from "./ui/sheet";
import { Tabs, TabsContent, TabsList, TabsTrigger } from "./ui/tabs";
import { Textarea } from "./ui/textarea";

const statusMeta = {
  idle: { label: "Sẵn sàng", variant: "secondary" },
  sending: { label: "Đang gửi", variant: "info" },
  completed: { label: "Hoàn tất", variant: "success" },
  clarification_required: { label: "Cần hỏi lại", variant: "warning" },
  confirmation_required: { label: "Chờ xác nhận", variant: "warning" },
  blocked: { label: "Bị chặn", variant: "danger" },
  unsupported: { label: "Không hỗ trợ", variant: "outline" },
  failed: { label: "Lỗi", variant: "danger" },
};

const eventMeta = {
  called: { label: "Đã gọi", variant: "success", icon: CheckCircle2, color: "text-emerald-500", bg: "bg-emerald-50", border: "bg-emerald-400" },
  selected: { label: "Đã chọn", variant: "info", icon: Wrench, color: "text-blue-500", bg: "bg-blue-50", border: "bg-blue-400" },
  requires_confirmation: { label: "Xác nhận", variant: "warning", icon: ShieldAlert, color: "text-amber-500", bg: "bg-amber-50", border: "bg-amber-400" },
  clarification: { label: "Cần hỏi", variant: "warning", icon: HelpCircle, color: "text-orange-500", bg: "bg-orange-50", border: "bg-orange-400" },
  failed: { label: "Lỗi", variant: "danger", icon: ShieldAlert, color: "text-red-500", bg: "bg-red-50", border: "bg-red-400" },
};

const flowMeta = {
  safe: { variant: "success", color: "text-emerald-600", bg: "bg-emerald-50", border: "border-emerald-200" },
  info: { variant: "info", color: "text-blue-600", bg: "bg-blue-50", border: "border-blue-200" },
  warning: { variant: "warning", color: "text-amber-600", bg: "bg-amber-50", border: "border-amber-200" },
  danger: { variant: "danger", color: "text-red-600", bg: "bg-red-50", border: "border-red-200" },
  muted: { variant: "secondary", color: "text-slate-500", bg: "bg-slate-50", border: "border-slate-200" },
};

const PROCESSING_STEPS = [
  "Kiểm tra đầu vào",
  "Đọc bộ nhớ",
  "Quyết định",
  "Chọn công cụ",
  "Gọi công cụ",
  "Kiểm tra đầu ra",
];

const COMPACT_FLOW_STATUSES = new Set([
  "blocked",
  "clarification_required",
  "unsupported",
  "failed",
]);

const HIDE_TOOL_SURFACE_STATUSES = new Set([
  "blocked",
  "clarification_required",
  "unsupported",
  "failed",
]);

function shouldHideToolSurface(status) {
  return HIDE_TOOL_SURFACE_STATUSES.has(status);
}

function visibleSelectedTools(data) {
  if (shouldHideToolSurface(data?.status)) return [];
  return data?.selected_tools || [];
}

function formatArgs(args) {
  if (!args || Object.keys(args).length === 0) return "No arguments";
  return JSON.stringify(args, null, 2);
}

function formatFlowValue(value) {
  if (value === null || value === undefined || value === "") return "-";
  if (Array.isArray(value)) return value.length ? value.join(", ") : "-";
  if (typeof value === "object") return JSON.stringify(value, null, 2);
  return String(value);
}

function formatMemoryContext(memoryContext) {
  if (!memoryContext) return "No relevant driver memory was attached.";

  const items = String(memoryContext)
    .split("\n")
    .map((line) => line.trim().replace(/^[-*]\s*/, ""))
    .filter(Boolean);

  if (!items.length) return "No relevant driver memory was attached.";
  return ["Retrieved memories (not current actions):", ...items.map((item) => `- ${item}`)].join("\n");
}

function nowLabel() {
  return new Date().toLocaleTimeString([], { hour: "2-digit", minute: "2-digit" });
}

function normalizeClimateDevice(device) {
  return device === "temperature" ? "temp" : device;
}

function normalizeToolCall(call) {
  const args = call.args || {};
  if (call.name !== "climate_control") {
    return call;
  }
  return {
    ...call,
    args: {
      ...args,
      device: normalizeClimateDevice(args.device),
    },
  };
}

function normalizeToolCalls(toolCalls) {
  return (toolCalls || []).map((call) => normalizeToolCall(call));
}

function filterVisibleFields(value, fieldVisibility = {}) {
  if (!value || typeof value !== "object" || Array.isArray(value)) return value;
  return Object.fromEntries(
    Object.entries(value).filter(([key]) => fieldVisibility[key] !== false)
  );
}

function normalizeActionClause(clause) {
  const match = clause.trim().match(/^climate\s+(temperature|temp)\s*=\s*([^()]+?)\s*\(([^)]*)\)$/i);
  if (!match) {
    return { key: clause.trim().toLowerCase(), text: clause.trim(), changed: false };
  }

  const value = match[2].trim();
  const position = match[3].trim() || "all";
  return {
    key: `climate|temp|${value}|${position}`,
    text: `climate temp = ${value} (${position})`,
    changed: match[1].toLowerCase() !== "temp",
  };
}

function normalizeAssistantContent(content) {
  if (typeof content !== "string") return content;

  const match = content.trim().match(/^([^:]+:\s*)(.+)$/s);
  if (!match || !match[2].includes(";")) return content;

  const prefix = match[1];
  const body = match[2].trim().replace(/\.$/, "");
  const seen = new Set();
  const clauses = [];
  let changed = false;

  for (const rawClause of body.split(";")) {
    const normalized = normalizeActionClause(rawClause);
    if (seen.has(normalized.key)) {
      changed = true;
      continue;
    }
    seen.add(normalized.key);
    clauses.push(normalized.text);
    changed = changed || normalized.changed;
  }

  if (!changed) return content;
  return `${prefix}${clauses.join("; ")}.`;
}

function makeToolEvents(data) {
  if (shouldHideToolSurface(data.status)) return [];

  const time = nowLabel();
  const calls = normalizeToolCalls(data.tool_executions?.length ? data.tool_executions : data.tool_calls || []);
  if (calls.length > 0) {
    return calls.map((call, index) => ({
      id: `${Date.now()}-${call.id || call.name || index}`,
      name: call.name || "(unknown)",
      args: call.args || {},
      result: call.result || call.data || null,
      status: data.status === "confirmation_required" ? "requires_confirmation" : "called",
      time,
    }));
  }

  const selectedTools = data.selected_tools || [];
  if (!selectedTools.length) return [];
  return selectedTools.map((name, index) => ({
    id: `${Date.now()}-${name}-${index}`,
    name,
    args: data.trace?.pending_intent?.known_arguments || {},
    status: data.status === "clarification_required" ? "clarification" : "selected",
    time,
  }));
}

function updateVehicleFromTools(toolCalls, onVehicleStateChange) {
  for (const call of normalizeToolCalls(toolCalls || [])) {
    if (call.result?.vehicle_state) {
      onVehicleStateChange(call.result.vehicle_state);
      continue;
    }
    const args = call.args || {};
    if (call.name === "climate_control" && normalizeClimateDevice(args.device) === "temp") {
      onVehicleStateChange({ temp: args.value });
    }
    if (call.name === "valet_guardian" && args.action === "activate") {
      onVehicleStateChange({ doorsLocked: true });
    }
    if (call.name === "navigation_route_planner" && args.destination) {
      onVehicleStateChange({ location: args.destination });
    }
  }
}

function hasExecutedTool(data) {
  return !shouldHideToolSurface(data.status) && Boolean((data.tool_executions || []).length);
}

function hasVehicleStateToolResult(data) {
  if (shouldHideToolSurface(data.status)) return false;
  return normalizeToolCalls(data.tool_executions || []).some((call) => call.result?.vehicle_state);
}

function makeAgentFlow(message) {
  const trace = message.trace || {};
  const toolEvents = message.toolEvents || [];
  const selectedTools = trace.selected_tools || message.selectedTools || [];
  const missingInfo = trace.missing_information || [];
  const pendingIntent = trace.pending_intent;
  const retryCount = trace.retry_count || 0;
  const finalStatus = trace.response_status || message.status || "completed";
  const hasMemory = Boolean(message.memoryContext);
  const inputGuard = trace.input_guard || {
    decision: message.status === "blocked" ? "unsafe" : "safe",
    category: null,
    reason: message.status === "blocked" ? message.content : "Request passed safety guard.",
  };
  const decisionOutput = trace.decision_output || {
    choice: trace.decision || message.decision || null,
    missing_information: missingInfo,
    clarification_question: trace.clarification_question || null,
    reason: "Decision output was reconstructed from trace.",
  };
  const selectorOutput = trace.selector_output || {
    status: selectedTools.length ? "SELECTED" : "NO_MATCH",
    selected_tools: selectedTools,
    reason: "Selector output was reconstructed from trace.",
  };
  const outputGuard = trace.output_guard || {
    decision: finalStatus === "blocked" ? "unsafe" : "safe",
    category: null,
    reason: finalStatus === "blocked" ? message.content : "Assistant output passed safety guard.",
  };

  if (COMPACT_FLOW_STATUSES.has(finalStatus)) {
    if (finalStatus === "blocked") {
      return [
        {
          label: "Kiểm tra đầu vào",
          status: inputGuard.decision,
          tone: "danger",
          detail: inputGuard.reason || message.content,
        },
        {
          label: "Phản hồi cuối",
          status: finalStatus,
          tone: "danger",
          detail: message.content,
        },
      ];
    }

    if (finalStatus === "clarification_required") {
      return [
        {
          label: "Quyết định",
          status: decisionOutput.choice || "ASK_FOLLOW_UP",
          tone: "warning",
          detail: decisionOutput.clarification_question || message.content,
        },
        {
          label: "Phản hồi cuối",
          status: finalStatus,
          tone: "warning",
          detail: message.content,
        },
      ];
    }

    return [
      {
        label: finalStatus === "unsupported" ? "Quyết định" : "Lỗi",
        status: finalStatus === "unsupported" ? (decisionOutput.choice || "NO_MATCH") : (message.lastError?.code || "failed"),
        tone: "danger",
        detail: message.lastError?.message || decisionOutput.reason || message.content,
      },
      {
        label: "Phản hồi cuối",
        status: finalStatus,
        tone: "danger",
        detail: message.content,
      },
    ];
  }

  const steps = [
    {
      label: "Kiểm tra đầu vào",
      status: inputGuard.decision,
      tone: inputGuard.decision === "unsafe" ? "danger" : "safe",
      detail: inputGuard.reason,
      json: inputGuard,
    },
    {
      label: "Đọc bộ nhớ",
      status: hasMemory ? "Đã tải" : "Không có",
      tone: hasMemory ? "info" : "muted",
      detail: formatMemoryContext(message.memoryContext),
      json: message.memoryContext ? { memoryContext: message.memoryContext } : null,
    },
    {
      label: "Quyết định",
      status: decisionOutput.choice || "-",
      tone: decisionOutput.choice === "ASK_FOLLOW_UP" ? "warning" : "info",
      detail: decisionOutput.reason || (missingInfo.length ? `Thiếu thông tin: ${formatFlowValue(missingInfo)}` : "Không thiếu thông tin."),
      json: decisionOutput,
    },
    {
      label: "Chọn công cụ",
      status: selectorOutput.status || "NO_MATCH",
      tone: selectorOutput.status === "AMBIGUOUS" ? "warning" : selectedTools.length ? "info" : "muted",
      detail: selectorOutput.reason || (selectedTools.length ? formatFlowValue(selectedTools) : "Agent không chọn công cụ nào."),
      json: selectorOutput,
    },
  ];

  if (message.confirmation) {
    steps.push({
      label: "Xác nhận",
      status: "Chờ duyệt",
      tone: "warning",
      detail: formatFlowValue(message.confirmation.tool_calls || message.confirmation),
      json: message.confirmation,
    });
  }

  if (toolEvents.length) {
    steps.push({
      label: "Chạy công cụ",
      status: `${toolEvents.length} lượt gọi`,
      tone: "safe",
      detail: toolEvents.map((tool) => `${tool.name}: ${tool.status}`).join("\n"),
      toolEvents,
      json: toolEvents.map((t) => ({ name: t.name, status: t.status, args: t.args, result: t.result })),
    });
  } else if (pendingIntent) {
    steps.push({
      label: "Ý định đang chờ",
      status: "Chờ người dùng",
      tone: "warning",
      detail: formatFlowValue(pendingIntent),
      json: pendingIntent,
    });
  }

  if (message.lastError || retryCount > 0) {
    steps.push({
      label: "Thử lại / Lỗi",
      status: message.lastError?.code || `${retryCount} lần thử lại`,
      tone: message.lastError ? "danger" : "warning",
      detail: message.lastError?.message || `Số lần thử lại: ${retryCount}`,
      json: message.lastError || { retryCount },
    });
  }

  steps.push({
    label: "Kiểm tra đầu ra",
    status: outputGuard.decision,
    tone: outputGuard.decision === "unsafe" ? "danger" : "safe",
    detail: outputGuard.reason,
    json: outputGuard,
  });

  steps.push({
    label: "Phản hồi cuối",
    status: finalStatus,
    tone: finalStatus === "failed" || finalStatus === "blocked" ? "danger" : "safe",
    detail: message.content,
    json: { status: finalStatus, content: message.content },
  });

  return steps;
}

function ProcessingIndicator({ expanded, onToggle, stepIndex }) {
  const currentStep = PROCESSING_STEPS[Math.min(stepIndex, PROCESSING_STEPS.length - 1)];

  return (
    <div className="w-full max-w-[82%]">
      <button
        type="button"
        onClick={onToggle}
        className="group inline-flex items-center gap-2 rounded-sm border border-indigo-100 bg-white px-4 py-3 text-sm font-medium text-indigo-700 shadow-sm transition-all hover:bg-indigo-50"
      >
        <Loader2 className="h-5 w-5 animate-spin text-blue-600" />
        <span className="leading-none mt-[1px]">Agent đang xử lý...</span>
        {expanded ? <ChevronDown className="h-4 w-4 text-indigo-400" /> : <ChevronRight className="h-4 w-4 text-indigo-400" />}
      </button>

      {expanded ? (
        <div className="mt-2 w-full max-w-md rounded-sm border border-indigo-100 bg-white p-3 shadow-sm">
          <div className="mb-2 text-xs font-semibold text-slate-500">
            {currentStep}
          </div>
          <div className="space-y-2">
            {PROCESSING_STEPS.map((step, index) => {
              const isDone = index < stepIndex;
              const isCurrent = index === stepIndex;

              return (
                <div key={step} className="flex items-center gap-2 text-xs text-slate-600">
                  <div className={
                    isDone
                      ? "flex h-5 w-5 items-center justify-center rounded-full bg-emerald-50 text-emerald-600"
                      : isCurrent
                        ? "flex h-5 w-5 items-center justify-center rounded-full bg-blue-50 text-blue-600"
                        : "flex h-5 w-5 items-center justify-center rounded-full bg-slate-50 text-slate-300"
                  }>
                    {isDone ? <Check className="h-3 w-3" /> : isCurrent ? <Loader2 className="h-3 w-3 animate-spin" /> : <span className="h-1.5 w-1.5 rounded-full bg-current" />}
                  </div>
                  <span className={isCurrent ? "font-semibold text-slate-900" : ""}>{step}</span>
                </div>
              );
            })}
          </div>
        </div>
      ) : null}
    </div>
  );
}

function MessageBubble({ message, uiSettings = { toolVisibility: {} } }) {
  const isUser = message.role === "user";
  const [toolsExpanded, setToolsExpanded] = useState(false);
  const visibleToolEvents = (message.toolEvents || []).filter(t => uiSettings?.toolVisibility?.[t.name]?.tool !== false);
  const agentFlow = !isUser && message.trace ? makeAgentFlow({ ...message, toolEvents: visibleToolEvents }) : [];

  return (
    <div className={isUser ? "flex justify-end" : "flex flex-col items-start gap-2.5"}>
      {agentFlow.length > 0 && (
        <div className="ml-1 w-full max-w-[82%]">
          <button 
            onClick={() => setToolsExpanded(!toolsExpanded)} 
            className="group flex items-center gap-2 rounded-sm border border-indigo-100 bg-white px-3 py-1.5 text-xs font-medium text-indigo-700 shadow-sm transition-all hover:bg-indigo-50"
            type="button"
          >
            <div className="flex h-6 w-6 items-center justify-center rounded-sm bg-indigo-100 text-indigo-600">
              <MessageSquareText className="h-3.5 w-3.5" />
            </div>
            Tiến trình: {agentFlow.length} bước
            {toolsExpanded ? <ChevronDown className="ml-1 h-4 w-4 text-indigo-400" /> : <ChevronRight className="ml-1 h-4 w-4 text-indigo-400" />}
          </button>
          
          {toolsExpanded && (
            <div className="mt-2.5 flex flex-col gap-2.5 pl-3">
              <div className="flex flex-col gap-2.5 rounded-sm border border-slate-200 bg-slate-50/50 p-3 shadow-sm">
                {agentFlow.map((step, index) => {
                  const meta = flowMeta[step.tone] || flowMeta.muted;

                  return (
                    <div key={`${step.label}-${index}`} className={`rounded-sm border ${meta.border} ${meta.bg} p-3`}>
                      <div className="flex items-start justify-between gap-3">
                        <div className="flex min-w-0 items-center gap-2">
                          <div className={`flex h-5 w-5 shrink-0 items-center justify-center rounded-full bg-white ${meta.color}`}>
                            <span className="text-[10px] font-bold">{index + 1}</span>
                          </div>
                          <div className="truncate text-[13px] font-semibold text-slate-900">{step.label}</div>
                        </div>
                        <Badge variant={meta.variant} className="shrink-0 px-2 py-0.5 text-[10px] uppercase tracking-wider">
                          {step.status}
                        </Badge>
                      </div>
                      {step.detail ? (
                        <pre className="ml-7 mt-2.5 max-h-32 overflow-auto whitespace-pre-wrap rounded-sm border border-white/80 bg-white/80 p-2 font-mono text-[11px] leading-5 text-slate-600">
                          {step.detail}
                        </pre>
                      ) : null}
                      {step.json ? (
                        <div className="ml-7 mt-2.5">
                          <div className="mb-1 text-[10px] font-semibold text-slate-500 uppercase tracking-wider">Đầu ra JSON</div>
                          <pre className="max-h-48 overflow-auto rounded-sm border border-slate-200 bg-slate-50 p-2 font-mono text-[11px] text-slate-700 shadow-sm">
                            {JSON.stringify(step.json, null, 2)}
                          </pre>
                        </div>
                      ) : null}
                    </div>
                  );
                })}
              </div>

              {visibleToolEvents.map((tool) => {
                const meta = eventMeta[tool.status] || eventMeta.selected;
                const Icon = meta.icon;
                const vis = uiSettings?.toolVisibility?.[tool.name] || { args: true, results: true };
                
                return (
                  <div key={tool.id} className="relative rounded-sm border border-slate-200 bg-white p-3 shadow-sm">
                    <div className={`absolute bottom-0 left-0 top-0 w-1 rounded-l-sm ${meta.border}`} />
                    <div className="flex items-start justify-between gap-3 pl-2">
                      <div className="min-w-0">
                        <div className="flex items-center gap-2">
                          <div className={`flex h-5 w-5 shrink-0 items-center justify-center rounded-full ${meta.bg} ${meta.color}`}>
                            <Icon className="h-3 w-3" />
                          </div>
                          <div className="truncate font-mono text-[13px] font-semibold text-slate-900">{tool.name}</div>
                        </div>
                      </div>
                      {vis.results !== false && (
                        <Badge variant={meta.variant} className="shrink-0 px-2 py-0.5 text-[10px] uppercase tracking-wider">
                          {meta.label}
                        </Badge>
                      )}
                    </div>
                    {tool.args && Object.keys(tool.args).length > 0 && vis.args !== false && (
                      <pre className="ml-7 mt-2.5 max-h-32 overflow-auto rounded-sm border border-slate-100 bg-slate-50/80 p-2 font-mono text-[11px] text-slate-600">
                        {formatArgs(filterVisibleFields(tool.args, vis.argFields))}
                      </pre>
                    )}
                    {tool.result && vis.results !== false && (
                      <pre className="ml-7 mt-2.5 max-h-44 overflow-auto rounded-sm border border-emerald-100 bg-emerald-50/60 p-2 font-mono text-[11px] text-slate-700">
                        {JSON.stringify(filterVisibleFields(tool.result, vis.resultFields), null, 2)}
                      </pre>
                    )}
                  </div>
                );
              })}
            </div>
          )}
        </div>
      )}

      <div
        className={
          isUser
            ? "max-w-[82%] rounded-md rounded-tr-none bg-indigo-600 px-5 py-4 text-sm leading-6 text-white shadow-md shadow-indigo-500/20 ring-1 ring-inset ring-white/10 transition-all duration-300 hover:shadow-lg"
            : "max-w-[82%] rounded-md rounded-tl-none border border-slate-200 bg-white px-5 py-4 text-sm leading-6 text-slate-800 shadow-sm transition-all duration-300 hover:shadow-md hover:border-indigo-200"
        }
      >
        <div className="mb-2 flex items-center gap-1.5 text-xs font-bold tracking-wide leading-none">
          {isUser ? <UserRound className="h-4 w-4 text-indigo-200" /> : <Bot className="h-4 w-4 text-indigo-600" />}
          <span className={isUser ? "text-indigo-100 mt-[1px]" : "text-indigo-600 mt-[1px]"}>
            {isUser ? "BẠN" : "AGENT"}
          </span>
          {message.status ? (
            <Badge variant={statusMeta[message.status]?.variant || "secondary"} className="px-1.5 py-0 text-[10px] uppercase tracking-wider">
              {statusMeta[message.status]?.label || message.status}
            </Badge>
          ) : null}
        </div>
        <div className="whitespace-pre-wrap">{message.content}</div>
      </div>
    </div>
  );
}

export default function ChatInterface({
  threadId,
  messages,
  latestResponse,
  driverId,
  onDriverIdChange,
  onThreadIdChange,
  onMessagesChange,
  onLatestResponseChange,
  onAgentUpdate,
  onVehicleStateChange,
  uiSettings,
}) {
  const [input, setInput] = useState("");
  const [isLoading, setIsLoading] = useState(false);
  const [confirmationDismissed, setConfirmationDismissed] = useState(false);
  const [debugOpen, setDebugOpen] = useState(false);
  const [processingExpanded, setProcessingExpanded] = useState(false);
  const [processingStepIndex, setProcessingStepIndex] = useState(0);
  const inputRef = useRef(null);

  const currentStatus = latestResponse?.status || (isLoading ? "sending" : "idle");
  const currentStatusMeta = statusMeta[currentStatus] || statusMeta.idle;
  const confirmation =
    !confirmationDismissed && latestResponse?.status === "confirmation_required"
      ? latestResponse.confirmation || {}
      : null;

  useEffect(() => {
    if (!isLoading) {
      return;
    }

    const interval = window.setInterval(() => {
      setProcessingStepIndex((current) => Math.min(current + 1, PROCESSING_STEPS.length - 1));
    }, 900);

    return () => window.clearInterval(interval);
  }, [isLoading]);

  const publishResponse = (data) => {
    onLatestResponseChange(data);
    onThreadIdChange(data.thread_id);

    const events = makeToolEvents(data);
    const responseSelectedTools = visibleSelectedTools(data);
    onMessagesChange((prev) => [
      ...prev,
      {
        role: "assistant",
        content: normalizeAssistantContent(data.message),
        status: data.status,
        decision: data.decision,
        selectedTools: responseSelectedTools,
        trace: data.trace || {},
        confirmation: data.confirmation,
        memoryContext: data.memory_context,
        lastError: data.last_error,
        toolEvents: events,
      },
    ]);
    
    setConfirmationDismissed(false);
    onAgentUpdate({
      status: data.status,
      decision: data.decision,
      threadId: data.thread_id,
      selectedTools: responseSelectedTools,
      message: data.message,
      hasToolExecution: hasExecutedTool(data),
    });

    if (hasVehicleStateToolResult(data) && data.vehicle_state) {
      onVehicleStateChange(data.vehicle_state);
    } else if (hasExecutedTool(data)) {
      updateVehicleFromTools(data.tool_executions?.length ? data.tool_executions : data.tool_calls || [], onVehicleStateChange);
    }
    window.setTimeout(() => inputRef.current?.focus(), 0);
  };

  const handleSend = async (event) => {
    event.preventDefault();
    if (!input.trim() || isLoading) return;

    const userMessage = input.trim();
    onMessagesChange((prev) => [...prev, { role: "user", content: userMessage }]);
    setInput("");
    setIsLoading(true);
    setProcessingExpanded(false);
    setProcessingStepIndex(0);
    onAgentUpdate({
      status: "sending",
      decision: null,
      threadId,
      selectedTools: [],
    });

    try {
      const data = await sendMessage({
        message: userMessage,
        threadId,
        driverId: driverId || "default-driver",
        disabledTools: uiSettings?.disabledTools || [],
      });
      publishResponse(data);
    } catch (error) {
      const message = "Không kết nối được backend API. Kiểm tra backend rồi thử lại.";
      onMessagesChange((prev) => [...prev, { role: "assistant", content: message, status: "failed" }]);
      onLatestResponseChange({ status: "failed", message, thread_id: threadId, last_error: { message: error.message } });
      onAgentUpdate({ status: "failed", decision: null, threadId, selectedTools: [] });
    } finally {
      setIsLoading(false);
    }
  };

  const handleResume = async (approved) => {
    if (!threadId || isLoading) return;
    onMessagesChange((prev) => [
      ...prev,
      { role: "user", content: approved ? "Đồng ý thực thi." : "Từ chối thực thi." },
    ]);
    setIsLoading(true);
    setProcessingExpanded(false);
    setProcessingStepIndex(0);

    try {
      const data = await resumeToolCall({ threadId, approved });
      setConfirmationDismissed(true);
      publishResponse(data);
    } catch (error) {
      const message = "Không resume được yêu cầu đang chờ xác nhận.";
      onMessagesChange((prev) => [...prev, { role: "assistant", content: message, status: "failed" }]);
      onLatestResponseChange({ status: "failed", message, thread_id: threadId, last_error: { message: error.message } });
      onAgentUpdate({ status: "failed", decision: null, threadId, selectedTools: [] });
    } finally {
      setIsLoading(false);
    }
  };

  return (
    <>
      <div className="flex h-full flex-col overflow-hidden">
        <div className="flex flex-col gap-4 p-4 pt-0 md:flex-row md:items-start md:justify-between hidden">
          {/* Debug Header - hidden in main view to match clean aesthetic but accessible via state if needed */}
          <div className="flex shrink-0 flex-nowrap items-center gap-2 mt-2">
            <Badge variant={currentStatusMeta.variant}>{currentStatusMeta.label}</Badge>
            <Button variant="outline" size="sm" onClick={() => setDebugOpen(true)} type="button">
              <Bug className="h-4 w-4" />
              Debug
            </Button>
          </div>
        </div>

        <div className="flex min-h-0 flex-1 flex-col gap-4">
          <ScrollArea className="min-h-[360px] flex-1 xl:min-h-0">
            <div className="space-y-4 pr-3">
              {messages.map((message, index) => (
                <MessageBubble key={`${message.role}-${index}-${message.created_at || ""}`} message={message} uiSettings={uiSettings} />
              ))}
              {isLoading ? (
                <div className="flex justify-start">
                  <ProcessingIndicator
                    expanded={processingExpanded}
                    onToggle={() => setProcessingExpanded((value) => !value)}
                    stepIndex={processingStepIndex}
                  />
                </div>
              ) : null}
            </div>
          </ScrollArea>

          {latestResponse?.status === "clarification_required" ? (
            <div className="flex items-start gap-3 rounded-lg border border-amber-200 bg-amber-50 p-3 text-sm text-amber-900">
              <CircleAlert className="mt-0.5 h-4 w-4" />
              <div>
                <div className="font-medium">Agent cần hỏi lại</div>
                <div className="mt-1">{latestResponse.message}</div>
              </div>
            </div>
          ) : null}

          <div className="flex flex-col">
            <form onSubmit={handleSend} className="relative flex items-end gap-1 rounded-sm border border-slate-200 bg-white p-1 shadow-sm focus-within:border-indigo-500 focus-within:ring-1 focus-within:ring-indigo-500 transition-all">
              <Textarea
                ref={inputRef}
                value={input}
                onChange={(event) => setInput(event.target.value)}
                placeholder="Ví dụ: Bật điều hòa 24 độ, dẫn đường đến Đà Lạt, phát nhạc..."
                disabled={isLoading}
                rows={1}
                className="min-h-[44px] max-h-[160px] w-full resize-none border-0 shadow-none focus-visible:ring-0 bg-transparent px-3 py-3 text-sm scrollbar-thin"
                onKeyDown={(event) => {
                  if (event.key === "Enter" && !event.shiftKey) {
                    event.preventDefault();
                    event.currentTarget.form?.requestSubmit();
                  }
                }}
              />
              <Button 
                type="submit" 
                size="icon"
                disabled={isLoading || !input.trim()}
                className="mb-0.5 mr-0.5 h-[38px] w-[38px] shrink-0 rounded-sm transition-all flex items-center justify-center"
              >
                <Send className="h-4 w-4 -ml-[1px]" />
              </Button>
            </form>
            <p className="mt-2 text-center text-[11px] font-medium text-slate-400">Enter để gửi, Shift+Enter xuống dòng</p>
          </div>
        </div>
      </div>

      <Dialog open={Boolean(confirmation)} onOpenChange={(open) => !open && setConfirmationDismissed(true)}>
        <DialogContent>
          <DialogHeader>
            <DialogTitle className="flex items-center gap-2">
              <ShieldCheck className="h-5 w-5 text-amber-600" />
              Xác nhận trước khi thực thi
            </DialogTitle>
            <DialogDescription>Tool này có thể thay đổi trạng thái xe hoặc thực hiện hành động nhạy cảm.</DialogDescription>
          </DialogHeader>
          <div className="space-y-3 rounded-lg bg-slate-50 p-3 text-sm">
            <div className="font-medium text-slate-800">{confirmation?.message || latestResponse?.message}</div>
            <pre className="max-h-56 overflow-auto rounded-md border border-slate-200 bg-white p-3 text-xs text-slate-600">
              {JSON.stringify(confirmation, null, 2)}
            </pre>
          </div>
          <DialogFooter>
            <Button variant="outline" onClick={() => handleResume(false)} disabled={isLoading}>
              <X className="h-4 w-4" />
              Từ chối
            </Button>
            <Button onClick={() => handleResume(true)} disabled={isLoading}>
              <Check className="h-4 w-4" />
              Đồng ý
            </Button>
          </DialogFooter>
        </DialogContent>
      </Dialog>

      <Sheet open={debugOpen} onOpenChange={setDebugOpen}>
        <SheetContent className="max-w-2xl">
          <SheetHeader>
            <SheetTitle>Agent debug</SheetTitle>
            <SheetDescription>Trace gọn để kiểm tra decision, selected tools và raw response.</SheetDescription>
          </SheetHeader>
          <Tabs defaultValue="trace">
            <TabsList>
              <TabsTrigger value="trace">Trace</TabsTrigger>
              <TabsTrigger value="tools">Tool calls</TabsTrigger>
              <TabsTrigger value="raw">Raw</TabsTrigger>
            </TabsList>
            <TabsContent value="trace">
              <pre className="max-h-[60vh] overflow-auto rounded-lg bg-slate-50 p-4 text-xs text-slate-700">
                {JSON.stringify(latestResponse?.trace || {}, null, 2)}
              </pre>
            </TabsContent>
            <TabsContent value="tools">
              <pre className="max-h-[60vh] overflow-auto rounded-lg bg-slate-50 p-4 text-xs text-slate-700">
                {JSON.stringify(latestResponse?.tool_calls || [], null, 2)}
              </pre>
            </TabsContent>
            <TabsContent value="raw">
              <pre className="max-h-[60vh] overflow-auto rounded-lg bg-slate-50 p-4 text-xs text-slate-700">
                {JSON.stringify(latestResponse || {}, null, 2)}
              </pre>
            </TabsContent>
          </Tabs>
          <Separator className="my-4" />
          <Button variant="outline" onClick={() => setDebugOpen(false)} type="button">
            Đóng
            <ChevronRight className="h-4 w-4" />
          </Button>
        </SheetContent>
      </Sheet>
    </>
  );
}
