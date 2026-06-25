"use client";

import { useEffect, useMemo, useState } from "react";
import { Bot, Car, RadioTower, PanelLeftClose, PanelLeftOpen } from "lucide-react";

import ChatInterface from "../components/ChatInterface";
import SessionRail from "../components/SessionRail";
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
        setMessages([welcomeMessage]);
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
      
      let msgs = detail.messages?.length ? [...detail.messages] : [welcomeMessage];
      const snapshot = snapshotFromDetail(detail);
      
      // Attempt to attach tool_events to the last assistant message if available
      if (detail.tool_events && detail.tool_events.length > 0) {
        const lastAsstIdx = msgs.findLastIndex(m => m.role === 'assistant');
        if (lastAsstIdx >= 0) {
           // We just store raw tool events here, ChatInterface will map them or they are already mapped
           msgs[lastAsstIdx].toolEvents = detail.tool_events.map((call, idx) => ({
              id: `hist-${idx}`,
              name: call.name || "(unknown)",
              args: call.args || {},
              status: "called",
              time: ""
           }));
        }
      }
      
      setMessages(msgs);
      setLatestResponse(detail.agent_snapshot?.latest_response || null);
      setAgentSnapshot(snapshot);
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
        setLatestResponse(null);
        setAgentSnapshot({ status: "idle", decision: null, threadId: null, selectedTools: [] });
        setRenameValue("");
      }
    }
  };


  const handleVehicleStateChange = (updates) => {
    setVehicleState((prev) => ({ ...prev, ...updates }));
  };

  return (
    <main className="h-screen bg-white text-slate-950 overflow-hidden">
      <div className="flex h-full w-full">
        {isSessionRailOpen && (
          <aside className="w-[260px] h-full shrink-0 border-r border-slate-200 hidden lg:block bg-[#f9f9f9]">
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

        <section className="relative flex flex-1 flex-col min-w-0 h-full">
          <div className="absolute top-0 left-0 p-3 z-10 flex items-center gap-2 bg-white/80 backdrop-blur-sm w-full">
            <Button
              variant="ghost"
              size="icon"
              className="text-slate-500 hover:bg-slate-100 h-9 w-9"
              onClick={() => setIsSessionRailOpen(!isSessionRailOpen)}
              title="Toggle Sidebar"
              type="button"
            >
              {isSessionRailOpen ? <PanelLeftClose className="h-5 w-5" /> : <PanelLeftOpen className="h-5 w-5" />}
            </Button>
            <span className="font-semibold text-slate-700 text-sm">Car Agent</span>
          </div>
          
          <div className="flex-1 px-4 pb-4 pt-14 sm:px-6 lg:px-8 min-h-0 flex flex-col">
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
            onVehicleStateChange={handleVehicleStateChange}
          />
          </div>
        </section>

        <aside className="w-[320px] h-full shrink-0 overflow-y-auto p-4 sm:px-6 lg:px-8 border-l border-slate-200 hidden xl:block bg-slate-50">
          <VehicleStatus
            state={vehicleState}
            driverId={driverId}
            onDriverIdChange={setDriverId}
            agentSnapshot={agentSnapshot}
          />
        </aside>
      </div>
    </main>
  );
}
