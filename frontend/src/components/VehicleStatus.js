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
    <div className="rounded-lg border border-slate-200 bg-slate-50 p-4">
      <div className="mb-3 flex items-center justify-between">
        <span className="text-sm text-slate-500">{label}</span>
        <Icon className="h-4 w-4 text-slate-400" />
      </div>
      <div className="text-2xl font-semibold tracking-normal text-slate-950">{value}</div>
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
    <Card>
      <CardHeader>
        <div className="flex items-start justify-between gap-3">
          <div>
            <CardTitle className="flex items-center gap-2">
              <CarFront className="h-5 w-5 text-blue-600" />
              Thông số xe
            </CardTitle>
            <CardDescription>Context đang gửi kèm hội thoại agent</CardDescription>
          </div>
          <Badge variant={statusVariant[snapshot.status] || "secondary"}>
            {snapshot.status || "idle"}
          </Badge>
        </div>
      </CardHeader>
      <CardContent className="space-y-5">
        <div className="grid grid-cols-2 gap-3">
          <MetricCard icon={BatteryCharging} label="Pin" value={`${data.battery}%`} helper="Ổn định" />
          <MetricCard icon={Gauge} label="Tầm hoạt động" value={`${data.range} km`} helper="Ước tính" />
          <MetricCard icon={Thermometer} label="Nhiệt độ" value={`${data.temp}°C`} helper="Cabin" />
          <MetricCard icon={MapPin} label="Vị trí" value={data.location} helper="Hiện tại" />
        </div>

        <div className="rounded-lg border border-slate-200 p-4">
          <div className="flex items-center justify-between">
            <div className="flex items-center gap-2 text-sm font-medium text-slate-700">
              {data.doorsLocked ? <Lock className="h-4 w-4 text-emerald-600" /> : <Unlock className="h-4 w-4 text-red-600" />}
              Cửa xe
            </div>
            <Badge variant={data.doorsLocked ? "success" : "danger"}>
              {data.doorsLocked ? "Đã khóa" : "Đang mở"}
            </Badge>
          </div>
        </div>

        <Separator />

        <div className="space-y-3">
          <label className="flex items-center gap-2 text-sm font-medium text-slate-700" htmlFor="driver-id">
            <UserRound className="h-4 w-4 text-slate-400" />
            Driver ID
          </label>
          <Input
            id="driver-id"
            value={driverId}
            onChange={(event) => onDriverIdChange(event.target.value)}
            placeholder="default-driver"
          />
          <p className="text-xs text-slate-500">Dùng để tách memory dài hạn giữa các tài xế khi test.</p>
        </div>

        <div className="space-y-2 rounded-lg bg-slate-50 p-4">
          <div className="text-xs font-semibold uppercase text-slate-500">Agent session</div>
          <div className="space-y-1 text-sm">
            <div className="flex justify-between gap-3">
              <span className="text-slate-500">Decision</span>
              <span className="truncate font-medium">{snapshot.decision || "Chưa có"}</span>
            </div>
            <div className="flex justify-between gap-3">
              <span className="text-slate-500">Thread</span>
              <span className="truncate font-mono text-xs">{snapshot.threadId || "Mới"}</span>
            </div>
          </div>
          <div className="flex flex-wrap gap-1.5 pt-2">
            {selectedTools.length ? (
              selectedTools.map((tool) => (
                <Badge key={tool} variant="outline">
                  {tool}
                </Badge>
              ))
            ) : (
              <span className="text-xs text-slate-500">Chưa chọn tool</span>
            )}
          </div>
        </div>
      </CardContent>
    </Card>
  );
}
