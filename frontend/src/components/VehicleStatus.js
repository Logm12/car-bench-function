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

function MetricCard({ icon: Icon, label, value, helper }) {
  return (
    <div className="rounded-lg border border-slate-200 bg-slate-50 p-3">
      <div className="mb-2 flex items-center justify-between gap-2">
        <span className="truncate text-sm text-slate-500">{label}</span>
        <Icon className="h-4 w-4 shrink-0 text-slate-400" />
      </div>
      <div className="truncate text-xl font-semibold tracking-normal text-slate-950">{value}</div>
      {helper ? <div className="mt-1 text-xs text-slate-500">{helper}</div> : null}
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
          <MetricCard icon={BatteryCharging} label="Battery" value={`${data.battery}%`} helper="Stable" />
          <MetricCard icon={Gauge} label="Range" value={`${data.range} km`} helper="Estimated" />
          <MetricCard icon={Thermometer} label="Temp" value={`${data.temp}°C`} helper="Cabin" />
          <MetricCard icon={MapPin} label="Location" value={data.location} helper="Current" />
        </div>

        <div className="rounded-lg border border-slate-200 p-3">
          <div className="flex items-center justify-between gap-3">
            <div className="flex items-center gap-2 text-sm font-medium text-slate-700">
              {data.doorsLocked ? <Lock className="h-4 w-4 text-emerald-600" /> : <Unlock className="h-4 w-4 text-red-600" />}
              Doors
            </div>
            <Badge variant={data.doorsLocked ? "success" : "danger"}>
              {data.doorsLocked ? "Locked" : "Open"}
            </Badge>
          </div>
        </div>

        <Separator />

        <div className="grid grid-cols-2 gap-3">
          <div className="space-y-2">
            <label className="flex items-center gap-2 text-sm font-medium text-slate-700" htmlFor="driver-id">
              <UserRound className="h-4 w-4 text-slate-400" />
              Driver ID
            </label>
            <Input
              id="driver-id"
              value={driverId}
              onChange={(event) => onDriverIdChange(event.target.value)}
              placeholder="default-driver"
              className="h-9"
            />
          </div>
          
          <div className="flex flex-col justify-center space-y-1.5 rounded-lg bg-slate-50 p-2 text-xs">
            <div className="flex justify-between gap-2">
              <span className="text-slate-500 font-semibold uppercase">Dec.</span>
              <span className="truncate font-medium">{snapshot.decision || "None"}</span>
            </div>
            <div className="flex justify-between gap-2">
              <span className="text-slate-500 font-semibold uppercase">Thr.</span>
              <span className="truncate font-mono">{snapshot.threadId || "New"}</span>
            </div>
          </div>
        </div>

        <div className="flex flex-wrap items-center gap-1.5 rounded-lg border border-slate-100 bg-white p-2">
          <span className="text-xs font-semibold uppercase text-slate-500 mr-1">Tools:</span>
          {selectedTools.length ? (
            selectedTools.map((tool) => (
              <Badge key={tool} variant="outline" className="px-1.5 py-0 text-[10px]">
                {tool}
              </Badge>
            ))
          ) : (
            <span className="text-xs text-slate-500">None</span>
          )}
        </div>
      </CardContent>
    </Card>
  );
}
