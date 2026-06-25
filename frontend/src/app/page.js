"use client";

import { useEffect, useMemo, useState } from "react";
import { Bot, Car, RadioTower, PanelLeftClose, PanelLeftOpen } from "lucide-react";

import ChatInterface from "../components/ChatInterface";
import SessionRail from "../components/SessionRail";
import ToolTimeline from "../components/ToolExecution";
import VehicleStatus from "../components/VehicleStatus";
import { Badge } from "../components/ui/badge";
import { Button } from "../components/ui/button";
import {
  createSession,
  deleteSession,
  getSession,
  listSessions,
  renameSession,
} from "../lib/agentApi";

const welcomeMessage = {
  role: "assistant",
  content: "Da san sang. Ban muon ra lenh gi cho xe?",
  status: "idle",
};

function snapshotFromDetail(detail) {
  const snapshot = detail?.agent_snapshot;
  if (!snapshot) {
    return {
      status: detail?.status || "idle",
      decision: null,
      threadId: detail?.thread_id || null,
      selectedTools: [],
    };
  }
  return {
    status: snapshot.status || detail.status || "idle",
    decision: snapshot.decision || null,
    threadId: detail.thread_id,
    selectedTools: snapshot.selected_tools || [],
  };
}

export default function Home() {
  const [sessions, setSessions] = useState([]);
  const [isSessionRailOpen, setIsSessionRailOpen] = useState(true);
  const [activeSessionId, setActiveSessionId] = useState(null);
  const [threadId, setThreadId] = useState(null);
  const [messages, setMessages] = useState([welcomeMessage]);
  const [toolEvents, setToolEvents] = useState([]);
  const [latestResponse, setLatestResponse] = useState(null);
  const [agentSnapshot, setAgentSnapshot] = useState({
    status: "idle",
    decision: null,
    threadId: null,
    selectedTools: [],
  });
  const [driverId, setDriverId] = useState("default-driver");
  const [renameValue, setRenameValue] = useState("");
  const [sessionLoading, setSessionLoading] = useState(false);
  const [vehicleState, setVehicleState] = useState({
    battery: 84,
    range: 256,
    temp: 24,
    location: "Home",
    doorsLocked: true,
  });

  const activeSession = useMemo(
    () => sessions.find((session) => session.id === activeSessionId) || null,
    [sessions, activeSessionId],
  );

  const refreshSessions = async (nextDriverId = driverId) => {
    const data = await listSessions(nextDriverId || "default-driver");
    setSessions(data);
    return data;
  };

  useEffect(() => {
    let cancelled = false;

    async function loadDriverSessions() {
      setSessionLoading(true);
      try {
        const data = await listSessions(driverId || "default-driver");
        if (cancelled) return;
        setSessions(data);
        setActiveSessionId(null);
        setThreadId(null);
        setMessages([welcomeMessage]);
        setToolEvents([]);
        setLatestResponse(null);
        setAgentSnapshot({ status: "idle", decision: null, threadId: null, selectedTools: [] });
        setRenameValue("");
      } catch {
        if (!cancelled) setSessions([]);
      } finally {
        if (!cancelled) setSessionLoading(false);
      }
    }

    loadDriverSessions();

    return () => {
      cancelled = true;
    };
  }, [driverId]);

  const hydrateSession = async (sessionId) => {
    setSessionLoading(true);
    try {
      const detail = await getSession(sessionId);
      setActiveSessionId(detail.id);
      setThreadId(detail.thread_id);
      setMessages(detail.messages?.length ? detail.messages : [welcomeMessage]);
      setToolEvents(detail.tool_events || []);
      setLatestResponse(detail.agent_snapshot?.latest_response || null);
      setAgentSnapshot(snapshotFromDetail(detail));
      setRenameValue(detail.title || "");
    } finally {
      setSessionLoading(false);
    }
  };

  const handleCreateSession = async () => {
    setSessionLoading(true);
    try {
      const detail = await createSession({ driverId: driverId || "default-driver", title: "Phien moi" });
      await refreshSessions();
      setActiveSessionId(detail.id);
      setThreadId(detail.thread_id);
      setMessages([welcomeMessage]);
      setToolEvents([]);
      setLatestResponse(null);
      setAgentSnapshot({ status: "idle", decision: null, threadId: detail.thread_id, selectedTools: [] });
      setRenameValue(detail.title || "");
    } finally {
      setSessionLoading(false);
    }
  };

  const handleSessionResolved = async (sessionId) => {
    setActiveSessionId(sessionId);
    const data = await refreshSessions();
    const session = data.find((item) => item.id === sessionId);
    if (session) setRenameValue(session.title || "");
  };

  const handleRename = async () => {
    if (!activeSessionId || !renameValue.trim()) return;
    const detail = await renameSession(activeSessionId, renameValue.trim());
    await refreshSessions();
    setRenameValue(detail.title || "");
  };

  const handleDelete = async (sessionId) => {
    await deleteSession(sessionId);
    const data = await refreshSessions();
    if (sessionId === activeSessionId) {
      const next = data[0];
      if (next) {
        await hydrateSession(next.id);
      } else {
        setActiveSessionId(null);
        setThreadId(null);
        setMessages([welcomeMessage]);
        setToolEvents([]);
        setLatestResponse(null);
        setAgentSnapshot({ status: "idle", decision: null, threadId: null, selectedTools: [] });
        setRenameValue("");
      }
    }
  };

  const handleToolEvents = (events) => {
    setToolEvents((prev) => [...events, ...prev].slice(0, 50));
  };

  const handleVehicleStateChange = (updates) => {
    setVehicleState((prev) => ({ ...prev, ...updates }));
  };

  return (
    <main className="min-h-screen bg-slate-50 text-slate-950">
      <header className="sticky top-0 z-20 border-b border-slate-200 bg-white/95 backdrop-blur">
        <div className="mx-auto flex h-20 w-full items-center justify-between gap-4 px-4 sm:px-6 lg:px-8">
          <div className="flex items-center gap-3">
            <Button
              variant="ghost"
              size="icon"
              className="hidden lg:flex h-9 w-9 text-slate-500 hover:text-slate-950"
              onClick={() => setIsSessionRailOpen(!isSessionRailOpen)}
              title="Toggle Sessions"
            >
              {isSessionRailOpen ? <PanelLeftClose className="h-5 w-5" /> : <PanelLeftOpen className="h-5 w-5" />}
            </Button>
            <div className="flex h-10 w-10 items-center justify-center rounded-lg bg-slate-950 text-white">
              <Bot className="h-5 w-5" />
            </div>
            <div>
              <h1 className="text-lg font-semibold tracking-normal text-slate-950">Car Agent Console</h1>
              <p className="text-sm text-slate-500">Session history, vehicle context and tool-call trace</p>
            </div>
          </div>
          <div className="hidden items-center gap-2 sm:flex">
            <Badge variant="outline" className="gap-1.5">
              <Car className="h-3.5 w-3.5" />
              {activeSession ? activeSession.title : "No session"}
            </Badge>
            <Badge variant="info" className="gap-1.5">
              <RadioTower className="h-3.5 w-3.5" />
              API localhost:8000
            </Badge>
          </div>
        </div>
      </header>

      <div
        className={`mx-auto grid min-h-[calc(100vh-80px)] w-full gap-4 px-4 py-4 sm:px-6 ${
          isSessionRailOpen ? "lg:grid-cols-[280px_minmax(0,1fr)_320px]" : "lg:grid-cols-[minmax(0,1fr)_320px]"
        } lg:px-8 xl:h-[calc(100vh-80px)] xl:overflow-hidden`}
      >
        {isSessionRailOpen && (
          <aside className="min-w-0 xl:min-h-0 hidden lg:block">
            <SessionRail
              sessions={sessions}
              activeSessionId={activeSessionId}
              isLoading={sessionLoading}
              renameValue={renameValue}
              onRenameValueChange={setRenameValue}
              onCreate={handleCreateSession}
              onSelect={hydrateSession}
              onRename={handleRename}
              onDelete={handleDelete}
            />
          </aside>
        )}

        <section className="min-w-0 xl:min-h-0 flex flex-col order-first lg:order-none h-[calc(100vh-100px)] lg:h-auto mb-6 lg:mb-0">
          <ChatInterface
            sessionId={activeSessionId}
            threadId={threadId}
            messages={messages}
            latestResponse={latestResponse}
            driverId={driverId}
            onDriverIdChange={setDriverId}
            onSessionResolved={handleSessionResolved}
            onThreadIdChange={setThreadId}
            onMessagesChange={setMessages}
            onLatestResponseChange={setLatestResponse}
            onNewSession={handleCreateSession}
            onAgentUpdate={setAgentSnapshot}
            onToolExecuted={handleToolEvents}
            onVehicleStateChange={handleVehicleStateChange}
          />
        </section>

        <aside className="flex min-w-0 flex-col gap-4 xl:min-h-0">
          <div className="lg:hidden mb-2">
            <SessionRail
              sessions={sessions}
              activeSessionId={activeSessionId}
              isLoading={sessionLoading}
              renameValue={renameValue}
              onRenameValueChange={setRenameValue}
              onCreate={handleCreateSession}
              onSelect={hydrateSession}
              onRename={handleRename}
              onDelete={handleDelete}
            />
          </div>
          <VehicleStatus
            state={vehicleState}
            driverId={driverId}
            onDriverIdChange={setDriverId}
            agentSnapshot={agentSnapshot}
          />
          <ToolTimeline tools={toolEvents} />
        </aside>
      </div>
    </main>
  );
}
