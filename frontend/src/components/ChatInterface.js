"use client";

import { useMemo, useRef, useState } from "react";
import {
  Bot,
  Bug,
  Check,
  ChevronRight,
  CircleAlert,
  Loader2,
  MessageSquareText,
  Send,
  ShieldCheck,
  UserRound,
  X,
} from "lucide-react";

import { Badge } from "./ui/badge";
import { Button } from "./ui/button";
import { Card, CardContent, CardDescription, CardHeader, CardTitle } from "./ui/card";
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

const API_BASE = "http://localhost:8000";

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

function nowLabel() {
  return new Date().toLocaleTimeString([], { hour: "2-digit", minute: "2-digit" });
}

function makeToolEvents(data) {
  if (["blocked", "unsupported"].includes(data.status)) return [];

  const time = nowLabel();
  const calls = data.tool_calls || [];
  if (calls.length > 0) {
    return calls.map((call, index) => ({
      id: `${Date.now()}-${call.id || call.name || index}`,
      name: call.name || "(unknown)",
      args: call.args || {},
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
  for (const call of toolCalls || []) {
    const args = call.args || {};
    if (call.name === "vehicle_control" && args.system === "climate" && args.device === "temp") {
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

function MessageBubble({ message }) {
  const isUser = message.role === "user";
  return (
    <div className={isUser ? "flex justify-end" : "flex justify-start"}>
      <div
        className={
          isUser
            ? "max-w-[82%] rounded-lg bg-slate-950 px-4 py-3 text-sm leading-6 text-white"
            : "max-w-[82%] rounded-lg border border-slate-200 bg-white px-4 py-3 text-sm leading-6 text-slate-800 shadow-sm"
        }
      >
        <div className="mb-1 flex items-center gap-2 text-xs font-medium opacity-70">
          {isUser ? <UserRound className="h-3.5 w-3.5" /> : <Bot className="h-3.5 w-3.5" />}
          {isUser ? "Bạn" : "Agent"}
          {message.status ? <Badge variant={statusMeta[message.status]?.variant || "secondary"}>{statusMeta[message.status]?.label || message.status}</Badge> : null}
        </div>
        <div className="whitespace-pre-wrap">{message.content}</div>
      </div>
    </div>
  );
}

export default function ChatInterface({
  driverId,
  onDriverIdChange,
  onAgentUpdate,
  onToolExecuted,
  onVehicleStateChange,
}) {
  const [messages, setMessages] = useState([
    {
      role: "assistant",
      content: "Xin chào. Tôi có thể điều khiển xe, dẫn đường, xử lý media và hỏi lại khi thiếu thông tin.",
      status: "idle",
    },
  ]);
  const [input, setInput] = useState("");
  const [isLoading, setIsLoading] = useState(false);
  const [threadId, setThreadId] = useState(null);
  const [latestResponse, setLatestResponse] = useState(null);
  const [confirmation, setConfirmation] = useState(null);
  const [debugOpen, setDebugOpen] = useState(false);
  const inputRef = useRef(null);

  const currentStatus = latestResponse?.status || (isLoading ? "sending" : "idle");
  const currentStatusMeta = statusMeta[currentStatus] || statusMeta.idle;

  const selectedTools = useMemo(() => latestResponse?.selected_tools || [], [latestResponse]);

  const publishResponse = (data) => {
    setLatestResponse(data);
    setThreadId(data.thread_id);
    setMessages((prev) => [...prev, { role: "assistant", content: data.message, status: data.status }]);
    setConfirmation(data.status === "confirmation_required" ? data.confirmation || {} : null);
    onAgentUpdate({
      status: data.status,
      decision: data.decision,
      threadId: data.thread_id,
      selectedTools: data.selected_tools || [],
    });

    const events = makeToolEvents(data);
    if (events.length) onToolExecuted(events);
    updateVehicleFromTools(data.tool_calls || [], onVehicleStateChange);

    window.setTimeout(() => inputRef.current?.focus(), 0);
  };

  const callAgent = async (path, body) => {
    const response = await fetch(`${API_BASE}${path}`, {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify(body),
    });
    if (!response.ok) {
      const detail = await response.text();
      throw new Error(detail || `HTTP ${response.status}`);
    }
    return response.json();
  };

  const handleSend = async (event) => {
    event.preventDefault();
    if (!input.trim() || isLoading) return;

    const userMessage = input.trim();
    setMessages((prev) => [...prev, { role: "user", content: userMessage }]);
    setInput("");
    setIsLoading(true);
    onAgentUpdate({
      status: "sending",
      decision: latestResponse?.decision,
      threadId,
      selectedTools,
    });

    try {
      const data = await callAgent("/api/chat", {
        message: userMessage,
        thread_id: threadId,
        driver_id: driverId || "default-driver",
      });
      publishResponse(data);
    } catch (error) {
      const message = "Không kết nối được backend API. Kiểm tra `python -m src.api` rồi thử lại.";
      setMessages((prev) => [...prev, { role: "assistant", content: message, status: "failed" }]);
      setLatestResponse({ status: "failed", message, thread_id: threadId, last_error: { message: error.message } });
      onAgentUpdate({ status: "failed", decision: latestResponse?.decision, threadId, selectedTools });
    } finally {
      setIsLoading(false);
    }
  };

  const handleResume = async (approved) => {
    if (!threadId || isLoading) return;
    setMessages((prev) => [
      ...prev,
      { role: "user", content: approved ? "Đồng ý thực thi." : "Từ chối thực thi." },
    ]);
    setIsLoading(true);

    try {
      const data = await callAgent("/api/resume", { thread_id: threadId, approved });
      setConfirmation(null);
      publishResponse(data);
    } catch (error) {
      const message = "Không resume được yêu cầu đang chờ xác nhận.";
      setMessages((prev) => [...prev, { role: "assistant", content: message, status: "failed" }]);
      setLatestResponse({ status: "failed", message, thread_id: threadId, last_error: { message: error.message } });
      onAgentUpdate({ status: "failed", decision: latestResponse?.decision, threadId, selectedTools });
    } finally {
      setIsLoading(false);
    }
  };

  const startNewThread = () => {
    setThreadId(null);
    setLatestResponse(null);
    setConfirmation(null);
    setMessages([
      {
        role: "assistant",
        content: "Đã tạo phiên mới. Bạn muốn ra lệnh gì cho xe?",
        status: "idle",
      },
    ]);
    onAgentUpdate({ status: "idle", decision: null, threadId: null, selectedTools: [] });
  };

  return (
    <>
      <Card className="flex min-h-[calc(100vh-112px)] flex-col">
        <CardHeader className="space-y-4">
          <div className="flex flex-col gap-3 md:flex-row md:items-start md:justify-between">
            <div>
              <CardTitle className="flex items-center gap-2">
                <MessageSquareText className="h-5 w-5 text-blue-600" />
                Hội thoại agent
              </CardTitle>
              <CardDescription>Agent chỉ gọi tool sau khi decision/selector cho phép và hỏi lại khi thiếu tham số.</CardDescription>
            </div>
            <div className="flex flex-wrap items-center gap-2">
              <Badge variant={currentStatusMeta.variant}>{currentStatusMeta.label}</Badge>
              <Button variant="outline" size="sm" onClick={() => setDebugOpen(true)} type="button">
                <Bug className="h-4 w-4" />
                Debug
              </Button>
              <Button variant="secondary" size="sm" onClick={startNewThread} type="button">
                Phiên mới
              </Button>
            </div>
          </div>

          <div className="grid gap-2 rounded-lg border border-slate-200 bg-slate-50 p-3 text-sm md:grid-cols-3">
            <div className="min-w-0">
              <div className="text-xs font-medium uppercase text-slate-500">Thread</div>
              <div className="truncate font-mono text-xs text-slate-800">{threadId || "Chưa tạo"}</div>
            </div>
            <div className="min-w-0">
              <div className="text-xs font-medium uppercase text-slate-500">Driver</div>
              <input
                value={driverId}
                onChange={(event) => onDriverIdChange(event.target.value)}
                className="mt-1 w-full rounded border border-slate-200 bg-white px-2 py-1 font-mono text-xs outline-none focus:border-blue-500"
              />
            </div>
            <div className="min-w-0">
              <div className="text-xs font-medium uppercase text-slate-500">Decision / tools</div>
              <div className="truncate text-xs text-slate-800">
                {latestResponse?.decision || "Chưa có"} {selectedTools.length ? `-> ${selectedTools.join(", ")}` : ""}
              </div>
            </div>
          </div>
        </CardHeader>

        <CardContent className="flex min-h-0 flex-1 flex-col gap-4">
          <ScrollArea className="min-h-[420px] flex-1 rounded-lg border border-slate-200 bg-slate-50 p-4">
            <div className="space-y-4 pr-3">
              {messages.map((message, index) => (
                <MessageBubble key={`${message.role}-${index}`} message={message} />
              ))}
              {isLoading ? (
                <div className="flex justify-start">
                  <div className="flex items-center gap-2 rounded-lg border border-slate-200 bg-white px-4 py-3 text-sm text-slate-500 shadow-sm">
                    <Loader2 className="h-4 w-4 animate-spin" />
                    Agent đang xử lý...
                  </div>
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

          <form onSubmit={handleSend} className="flex flex-col gap-3">
            <Textarea
              ref={inputRef}
              value={input}
              onChange={(event) => setInput(event.target.value)}
              placeholder="Ví dụ: Bật điều hòa 24 độ, dẫn đường đến Đà Lạt, phát nhạc Trịnh Công Sơn..."
              disabled={isLoading}
              onKeyDown={(event) => {
                if (event.key === "Enter" && !event.shiftKey) {
                  event.preventDefault();
                  event.currentTarget.form?.requestSubmit();
                }
              }}
            />
            <div className="flex items-center justify-between gap-3">
              <p className="text-xs text-slate-500">Enter để gửi, Shift+Enter để xuống dòng.</p>
              <Button type="submit" disabled={isLoading || !input.trim()}>
                <Send className="h-4 w-4" />
                Gửi
              </Button>
            </div>
          </form>
        </CardContent>
      </Card>

      <Dialog open={Boolean(confirmation)} onOpenChange={(open) => !open && setConfirmation(null)}>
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
