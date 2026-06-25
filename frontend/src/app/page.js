"use client";

import { useState } from "react";
import { Bot, Car, RadioTower } from "lucide-react";

import ChatInterface from "../components/ChatInterface";
import ToolTimeline from "../components/ToolExecution";
import VehicleStatus from "../components/VehicleStatus";
import { Badge } from "../components/ui/badge";

export default function Home() {
  const [toolEvents, setToolEvents] = useState([]);
  const [agentSnapshot, setAgentSnapshot] = useState({
    status: "idle",
    decision: null,
    threadId: null,
    selectedTools: [],
  });
  const [driverId, setDriverId] = useState("default-driver");
  const [vehicleState, setVehicleState] = useState({
    battery: 84,
    range: 256,
    temp: 24,
    location: "Home",
    doorsLocked: true,
  });

  const handleToolEvents = (events) => {
    setToolEvents((prev) => [...events, ...prev].slice(0, 50));
  };

  const handleVehicleStateChange = (updates) => {
    setVehicleState((prev) => ({ ...prev, ...updates }));
  };

  return (
    <main className="min-h-screen bg-slate-50 text-slate-950">
      <header className="sticky top-0 z-20 border-b border-slate-200 bg-white/95 backdrop-blur">
        <div className="mx-auto flex max-w-7xl items-center justify-between gap-4 px-4 py-4 sm:px-6 lg:px-8">
          <div className="flex items-center gap-3">
            <div className="flex h-10 w-10 items-center justify-center rounded-lg bg-slate-950 text-white">
              <Bot className="h-5 w-5" />
            </div>
            <div>
              <h1 className="text-lg font-semibold tracking-normal">Car Agent Console</h1>
              <p className="text-sm text-slate-500">Theo dõi hội thoại, quyết định và tool-call theo thời gian thực</p>
            </div>
          </div>
          <div className="hidden items-center gap-2 sm:flex">
            <Badge variant="outline" className="gap-1.5">
              <Car className="h-3.5 w-3.5" />
              Vehicle online
            </Badge>
            <Badge variant="info" className="gap-1.5">
              <RadioTower className="h-3.5 w-3.5" />
              API localhost:8000
            </Badge>
          </div>
        </div>
      </header>

      <div className="mx-auto grid max-w-7xl gap-4 px-4 py-4 sm:px-6 lg:grid-cols-[360px_minmax(0,1fr)] lg:px-8">
        <aside className="flex min-w-0 flex-col gap-4">
          <VehicleStatus
            state={vehicleState}
            driverId={driverId}
            onDriverIdChange={setDriverId}
            agentSnapshot={agentSnapshot}
          />
          <ToolTimeline tools={toolEvents} />
        </aside>

        <section className="min-w-0">
          <ChatInterface
            driverId={driverId}
            onDriverIdChange={setDriverId}
            onAgentUpdate={setAgentSnapshot}
            onToolExecuted={handleToolEvents}
            onVehicleStateChange={handleVehicleStateChange}
          />
        </section>
      </div>
    </main>
  );
}
