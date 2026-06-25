"use client";

import { BatteryCharging, CarFront, Gauge, Lock, MapPin, Thermometer, Unlock, UserRound } from "lucide-react";

import { Badge } from "./ui/badge";
import { Card, CardContent, CardDescription, CardHeader, CardTitle } from "./ui/card";
import { Input } from "./ui/input";
import { Separator } from "./ui/separator";

const statusVariant = {
  idle: "secondary",
  completed: "success",
  clarification_required: "warning",
  confirmation_required: "warning",
  blocked: "danger",
  unsupported: "outline",
  failed: "danger",
};

function MetricCard({ icon: Icon, label, value, helper, iconColor }) {
  return (
    <div className="group relative overflow-hidden rounded-xl border border-slate-200 bg-white p-3.5 shadow-sm transition-all hover:shadow-md">
      <div className="absolute -right-4 -top-4 h-16 w-16 rounded-full bg-slate-50 opacity-50 transition-transform group-hover:scale-150" />
      <div className="relative mb-2.5 flex items-center justify-between gap-2">
        <span className="truncate text-sm font-medium text-slate-500">{label}</span>
        <div className={`flex h-7 w-7 items-center justify-center rounded-lg ${iconColor || 'bg-slate-100 text-slate-500'}`}>
          <Icon className="h-4 w-4 shrink-0" />
        </div>
      </div>
      <div className="relative truncate text-xl font-bold tracking-tight text-slate-900">{value}</div>
      {helper ? <div className="relative mt-1 text-xs font-medium text-slate-400">{helper}</div> : null}
    </div>
  );
}

export default function VehicleStatus({ state, driverId, onDriverIdChange, agentSnapshot }) {
  const data = state || {
    battery: 84,
    range: 256,
    temp: 24,
    location: "Home",
    doorsLocked: true,
  };
  const snapshot = agentSnapshot || {};
  const selectedTools = snapshot.selectedTools || [];

  return (
    <Card className="shrink-0 overflow-hidden">
      <CardHeader className="p-4 pb-3">
        <div className="flex items-start justify-between gap-3">
          <div className="min-w-0">
            <CardTitle className="flex items-center gap-2 text-base">
              <CarFront className="h-5 w-5 text-blue-600" />
              Vehicle
            </CardTitle>
            <CardDescription className="mt-1 leading-5">Context sent with the agent turn</CardDescription>
          </div>
          <Badge variant={statusVariant[snapshot.status] || "secondary"} className="shrink-0">
            {snapshot.status || "idle"}
          </Badge>
        </div>
      </CardHeader>
      <CardContent className="space-y-4 p-4 pt-0">
        <div className="grid grid-cols-2 gap-3">
          <MetricCard icon={BatteryCharging} label="Battery" value={`${data.battery}%`} helper="Stable" iconColor="bg-emerald-100 text-emerald-700" />
          <MetricCard icon={Gauge} label="Range" value={`${data.range} km`} helper="Estimated" iconColor="bg-blue-100 text-blue-700" />
          <MetricCard icon={Thermometer} label="Temp" value={`${data.temp}°C`} helper="Cabin" iconColor="bg-orange-100 text-orange-700" />
          <MetricCard icon={MapPin} label="Location" value={data.location} helper="Current" iconColor="bg-purple-100 text-purple-700" />
        </div>

        <div className="rounded-xl border border-slate-200 bg-white p-3 shadow-sm transition-all hover:shadow-md">
          <div className="flex items-center justify-between gap-3">
            <div className="flex items-center gap-2.5 text-sm font-semibold text-slate-800">
              <div className={`flex h-8 w-8 items-center justify-center rounded-lg ${data.doorsLocked ? 'bg-emerald-100 text-emerald-600' : 'bg-red-100 text-red-600'}`}>
                {data.doorsLocked ? <Lock className="h-4 w-4" /> : <Unlock className="h-4 w-4" />}
              </div>
              Doors Status
            </div>
            <Badge variant={data.doorsLocked ? "success" : "danger"} className="px-2.5 py-0.5 text-[11px] uppercase tracking-wider">
              {data.doorsLocked ? "Locked" : "Open"}
            </Badge>
          </div>
        </div>

        <div className="rounded-xl border border-slate-200 bg-slate-50/50 p-3.5 shadow-sm">
          <div className="grid grid-cols-2 gap-4">
            <div>
              <label className="mb-1.5 flex items-center gap-1.5 text-[11px] font-semibold uppercase tracking-wider text-slate-500" htmlFor="driver-id">
                <UserRound className="h-3.5 w-3.5" />
                Driver
              </label>
              <Input
                id="driver-id"
                value={driverId}
                onChange={(event) => onDriverIdChange(event.target.value)}
                placeholder="default-driver"
                className="h-8 bg-white text-xs shadow-sm"
              />
            </div>
            
            <div className="flex flex-col justify-end space-y-1.5">
              <div className="flex items-center justify-between rounded-md border border-slate-100 bg-white px-2 py-1.5 text-[11px] shadow-sm">
                <span className="font-semibold text-slate-400">DEC</span>
                <span className="truncate font-medium text-slate-700 max-w-[60px]">{snapshot.decision || "None"}</span>
              </div>
              <div className="flex items-center justify-between rounded-md border border-slate-100 bg-white px-2 py-1.5 text-[11px] shadow-sm">
                <span className="font-semibold text-slate-400">THR</span>
                <span className="truncate font-mono text-slate-700 max-w-[60px]">{snapshot.threadId || "New"}</span>
              </div>
            </div>
          </div>

          <div className="mt-3.5 flex items-center gap-2">
            <span className="text-[11px] font-semibold uppercase tracking-wider text-slate-500">Tools:</span>
            <div className="flex flex-wrap gap-1.5">
              {selectedTools.length ? (
                selectedTools.map((tool) => (
                  <Badge key={tool} variant="secondary" className="border-slate-200 bg-white px-1.5 py-0 text-[10px] shadow-sm hover:bg-slate-50">
                    {tool}
                  </Badge>
                ))
              ) : (
                <span className="text-[11px] italic text-slate-400">None selected</span>
              )}
            </div>
          </div>
        </div>
      </CardContent>
    </Card>
  );
}
