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

import { resumeToolCall, sendMessage } from "../lib/agentApi";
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

const statusMeta = {
  idle: { label: "San sang", variant: "secondary" },
  sending: { label: "Dang gui", variant: "info" },
  completed: { label: "Hoan tat", variant: "success" },
  clarification_required: { label: "Can hoi lai", variant: "warning" },
  confirmation_required: { label: "Cho xac nhan", variant: "warning" },
  blocked: { label: "Bi chan", variant: "danger" },
  unsupported: { label: "Khong ho tro", variant: "outline" },
  failed: { label: "Loi", variant: "danger" },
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
          {isUser ? "Ban" : "Agent"}
          {message.status ? (
            <Badge variant={statusMeta[message.status]?.variant || "secondary"}>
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
  sessionId,
  threadId,
  messages,
  latestResponse,
  driverId,
  onDriverIdChange,
  onSessionResolved,
  onThreadIdChange,
  onMessagesChange,
  onLatestResponseChange,
  onNewSession,
  onAgentUpdate,
  onToolExecuted,
  onVehicleStateChange,
}) {
  const [input, setInput] = useState("");
  const [isLoading, setIsLoading] = useState(false);
  const [confirmationDismissed, setConfirmationDismissed] = useState(false);
  const [debugOpen, setDebugOpen] = useState(false);
  const inputRef = useRef(null);

  const currentStatus = latestResponse?.status || (isLoading ? "sending" : "idle");
  const currentStatusMeta = statusMeta[currentStatus] || statusMeta.idle;
  const selectedTools = useMemo(() => latestResponse?.selected_tools || [], [latestResponse]);
  const confirmation =
    !confirmationDismissed && latestResponse?.status === "confirmation_required"
      ? latestResponse.confirmation || {}
      : null;

  const publishResponse = (data) => {
    onLatestResponseChange(data);
    onThreadIdChange(data.thread_id);
    if (data.session_id) onSessionResolved(data.session_id);
    onMessagesChange((prev) => [...prev, { role: "assistant", content: data.message, status: data.status }]);
    setConfirmationDismissed(false);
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

  const handleSend = async (event) => {
    event.preventDefault();
    if (!input.trim() || isLoading) return;

    const userMessage = input.trim();
    onMessagesChange((prev) => [...prev, { role: "user", content: userMessage }]);
    setInput("");
    setIsLoading(true);
    onAgentUpdate({
      status: "sending",
      decision: latestResponse?.decision,
      threadId,
      selectedTools,
    });

    try {
      const data = await sendMessage({
        message: userMessage,
        sessionId,
        threadId,
        driverId: driverId || "default-driver",
      });
      publishResponse(data);
    } catch (error) {
      const message = "Khong ket noi duoc backend API. Kiem tra backend roi thu lai.";
      onMessagesChange((prev) => [...prev, { role: "assistant", content: message, status: "failed" }]);
      onLatestResponseChange({ status: "failed", message, session_id: sessionId, thread_id: threadId, last_error: { message: error.message } });
      onAgentUpdate({ status: "failed", decision: latestResponse?.decision, threadId, selectedTools });
    } finally {
      setIsLoading(false);
    }
  };

  const handleResume = async (approved) => {
    if (!threadId || isLoading) return;
    onMessagesChange((prev) => [
      ...prev,
      { role: "user", content: approved ? "Dong y thuc thi." : "Tu choi thuc thi." },
    ]);
    setIsLoading(true);

    try {
      const data = await resumeToolCall({ sessionId, threadId, approved });
      setConfirmationDismissed(true);
      publishResponse(data);
    } catch (error) {
      const message = "Khong resume duoc yeu cau dang cho xac nhan.";
      onMessagesChange((prev) => [...prev, { role: "assistant", content: message, status: "failed" }]);
      onLatestResponseChange({ status: "failed", message, session_id: sessionId, thread_id: threadId, last_error: { message: error.message } });
      onAgentUpdate({ status: "failed", decision: latestResponse?.decision, threadId, selectedTools });
    } finally {
      setIsLoading(false);
    }
  };

  return (
    <>
      <Card className="flex h-full min-h-[620px] flex-col overflow-hidden xl:min-h-0">
        <CardHeader className="space-y-4 p-4 pb-3">
          <div className="flex flex-col gap-3 md:flex-row md:items-start md:justify-between">
            <div className="min-w-0">
              <CardTitle className="flex items-center gap-2 text-base">
                <MessageSquareText className="h-5 w-5 text-blue-600" />
                Hoi thoai agent
              </CardTitle>
              <CardDescription className="mt-1 leading-5">Agent calls selected tools and keeps each session available.</CardDescription>
            </div>
            <div className="flex shrink-0 flex-nowrap items-center gap-2">
              <Badge variant={currentStatusMeta.variant}>{currentStatusMeta.label}</Badge>
              <Button variant="outline" size="sm" onClick={() => setDebugOpen(true)} type="button">
                <Bug className="h-4 w-4" />
                Debug
              </Button>
              <Button variant="secondary" size="sm" onClick={onNewSession} type="button">
                Phien moi
              </Button>
            </div>
          </div>

          <div className="grid gap-3 rounded-lg border border-slate-200 bg-slate-50 p-3 text-sm md:grid-cols-[minmax(0,1fr)_170px_minmax(0,1fr)]">
            <div className="min-w-0">
              <div className="text-xs font-medium uppercase text-slate-500">Session</div>
              <div className="truncate font-mono text-xs text-slate-800">{sessionId || "Chua tao"}</div>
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
                {latestResponse?.decision || "Chua co"} {selectedTools.length ? `-> ${selectedTools.join(", ")}` : ""}
              </div>
            </div>
          </div>
        </CardHeader>

        <CardContent className="flex min-h-0 flex-1 flex-col gap-4 p-4 pt-0">
          <ScrollArea className="min-h-[360px] flex-1 rounded-lg border border-slate-200 bg-slate-50 p-4 xl:min-h-0">
            <div className="space-y-4 pr-3">
              {messages.map((message, index) => (
                <MessageBubble key={`${message.role}-${index}-${message.created_at || ""}`} message={message} />
              ))}
              {isLoading ? (
                <div className="flex justify-start">
                  <div className="flex items-center gap-2 rounded-lg border border-slate-200 bg-white px-4 py-3 text-sm text-slate-500 shadow-sm">
                    <Loader2 className="h-4 w-4 animate-spin" />
                    Agent dang xu ly...
                  </div>
                </div>
              ) : null}
            </div>
          </ScrollArea>

          {latestResponse?.status === "clarification_required" ? (
            <div className="flex items-start gap-3 rounded-lg border border-amber-200 bg-amber-50 p-3 text-sm text-amber-900">
              <CircleAlert className="mt-0.5 h-4 w-4" />
              <div>
                <div className="font-medium">Agent can hoi lai</div>
                <div className="mt-1">{latestResponse.message}</div>
              </div>
            </div>
          ) : null}

          <form onSubmit={handleSend} className="flex flex-col gap-3">
            <Textarea
              ref={inputRef}
              value={input}
              onChange={(event) => setInput(event.target.value)}
              placeholder="Vi du: Bat dieu hoa 24 do, dan duong den Da Lat, phat nhac..."
              disabled={isLoading}
              onKeyDown={(event) => {
                if (event.key === "Enter" && !event.shiftKey) {
                  event.preventDefault();
                  event.currentTarget.form?.requestSubmit();
                }
              }}
            />
            <div className="flex items-center justify-between gap-3">
              <p className="text-xs text-slate-500">Enter de gui, Shift+Enter de xuong dong.</p>
              <Button type="submit" disabled={isLoading || !input.trim()}>
                <Send className="h-4 w-4" />
                Gui
              </Button>
            </div>
          </form>
        </CardContent>
      </Card>

      <Dialog open={Boolean(confirmation)} onOpenChange={(open) => !open && setConfirmationDismissed(true)}>
        <DialogContent>
          <DialogHeader>
            <DialogTitle className="flex items-center gap-2">
              <ShieldCheck className="h-5 w-5 text-amber-600" />
              Xac nhan truoc khi thuc thi
            </DialogTitle>
            <DialogDescription>Tool nay co the thay doi trang thai xe hoac thuc hien hanh dong nhay cam.</DialogDescription>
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
              Tu choi
            </Button>
            <Button onClick={() => handleResume(true)} disabled={isLoading}>
              <Check className="h-4 w-4" />
              Dong y
            </Button>
          </DialogFooter>
        </DialogContent>
      </Dialog>

      <Sheet open={debugOpen} onOpenChange={setDebugOpen}>
        <SheetContent className="max-w-2xl">
          <SheetHeader>
            <SheetTitle>Agent debug</SheetTitle>
            <SheetDescription>Trace gon de kiem tra decision, selected tools va raw response.</SheetDescription>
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
            Dong
            <ChevronRight className="h-4 w-4" />
          </Button>
        </SheetContent>
      </Sheet>
    </>
  );
}
