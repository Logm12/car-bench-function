"use client";

import {
  Armchair,
  BatteryCharging,
  CarFront,
  Fan,
  Gauge,
  Lightbulb,
  Lock,
  PanelTopOpen,
  ShieldCheck,
  Sparkles,
  Thermometer,
  Unlock,
  UserRound,
  Wind,
  Brain,
} from "lucide-react";

import { Badge } from "./ui/badge";
import { Card, CardContent, CardDescription, CardHeader, CardTitle } from "./ui/card";

const statusVariant = {
  idle: "secondary",
  completed: "success",
  clarification_required: "warning",
  confirmation_required: "warning",
  blocked: "danger",
  unsupported: "outline",
  failed: "danger",
};

const compactStatuses = new Set([
  "blocked",
  "clarification_required",
  "unsupported",
  "failed",
]);

const fallbackState = {
  stateId: "driver_vs_001",
  battery: 84,
  range: 256,
  climate: {
    ac_on: true,
    fan_speed: 3,
    temp_driver: 24,
    temp_passenger: 24,
    defrost: false,
    fan_direction: "face",
    recirculation: false,
    steering_heat: false,
  },
  windows: { driver: 0, passenger: 0, rear_left: 0, rear_right: 0, sunroof_shade: 0 },
  doors: { locked: true },
  body: {
    sunroof: 0,
    mirrors: { left: "unfolded", right: "unfolded" },
    trunk: "closed",
    charge_port: "closed",
  },
  seats: {
    driver: { seat_heat: 0, seat_cool: 1, massage: 0 },
    passenger: { seat_heat: 0, seat_cool: 1, massage: 0 },
    rear_left: { seat_heat: 0, seat_cool: 0, massage: 0 },
    rear_right: { seat_heat: 0, seat_cool: 0, massage: 0 },
  },
  lights: { ambient: "blue", cabin_light: "off", headlight: "auto", fog_light: "off" },
  display: { brightness: 70 },
  drive: { drive_mode: "normal", regen_brake: "medium", adas_settings: "enabled" },
  comfort: { perfume_diffuser: "low", privacy_mode: false },
  source: "local fallback",
};

function normalizeVehicleState(state) {
  const climate = { ...fallbackState.climate, ...(state?.climate || {}) };
  const doors = { ...fallbackState.doors, ...(state?.doors || {}) };

  return {
    ...fallbackState,
    ...state,
    stateId: state?.stateId || state?.state_id || fallbackState.stateId,
    battery: state?.battery ?? state?.battery_soc ?? fallbackState.battery,
    range: state?.range ?? state?.range_km ?? fallbackState.range,
    climate: {
      ...climate,
      temp_driver: state?.temp ?? climate.temp_driver,
      temp_passenger: state?.passengerTemp ?? climate.temp_passenger,
      ac_on: state?.acOn ?? climate.ac_on,
      fan_speed: state?.fanSpeed ?? climate.fan_speed,
    },
    windows: { ...fallbackState.windows, ...(state?.windows || {}) },
    doors: {
      ...doors,
      locked: state?.doorsLocked ?? doors.locked,
    },
    body: {
      ...fallbackState.body,
      ...(state?.body || {}),
      mirrors: { ...fallbackState.body.mirrors, ...(state?.body?.mirrors || {}) },
    },
    seats: {
      driver: { ...fallbackState.seats.driver, ...(state?.seats?.driver || {}) },
      passenger: { ...fallbackState.seats.passenger, ...(state?.seats?.passenger || {}) },
      rear_left: { ...fallbackState.seats.rear_left, ...(state?.seats?.rear_left || {}) },
      rear_right: { ...fallbackState.seats.rear_right, ...(state?.seats?.rear_right || {}) },
    },
    lights: { ...fallbackState.lights, ...(state?.lights || {}) },
    display: { ...fallbackState.display, ...(state?.display || {}) },
    drive: { ...fallbackState.drive, ...(state?.drive || {}) },
    comfort: { ...fallbackState.comfort, ...(state?.comfort || {}) },
  };
}

function formatPercent(value) {
  return value === null || value === undefined ? "-" : `${value}%`;
}

function formatTemp(value) {
  return value === null || value === undefined ? "-" : `${value} C`;
}

function formatBool(value) {
  return value ? "Bật" : "Tắt";
}

function formatValue(value, suffix = "") {
  if (value === null || value === undefined || value === "") {
    return "-";
  }
  return `${value}${suffix}`;
}

function SummaryTile({ icon: Icon, label, value, helper, className }) {
  return (
    <div className="min-w-0 rounded-sm border border-slate-200 bg-white p-3 shadow-sm">
      <div className="mb-2 flex items-center justify-between gap-2">
        <div className={`flex h-8 w-8 shrink-0 items-center justify-center rounded-sm ${className || "bg-slate-100 text-slate-600"}`}>
          <Icon className="h-5 w-5" />
        </div>
        <span className="truncate text-[10px] font-bold uppercase text-slate-400">{label}</span>
      </div>
      <div className="truncate text-lg font-bold text-slate-900">{value}</div>
      {helper ? <div className="mt-0.5 truncate text-[11px] font-medium text-slate-500">{helper}</div> : null}
    </div>
  );
}

function InfoSection({ icon: Icon, title, children }) {
  return (
    <section className="rounded-sm border border-slate-200 bg-white p-3 shadow-sm">
      <div className="mb-2.5 flex items-center gap-2 text-xs font-bold uppercase text-indigo-500">
        <Icon className="h-4 w-4 text-indigo-400" />
        <span>{title}</span>
      </div>
      <div className="grid grid-cols-2 gap-2">{children}</div>
    </section>
  );
}

function InfoItem({ label, value }) {
  return (
    <div className="min-w-0 rounded-sm border border-slate-100 bg-slate-50/50 px-2.5 py-2">
      <div className="truncate text-[10px] font-semibold uppercase text-slate-500">{label}</div>
      <div className="mt-0.5 truncate text-xs font-semibold text-slate-900">{value}</div>
    </div>
  );
}

function SeatItem({ label, seat }) {
  return (
    <InfoItem
      label={label}
      value={`H ${formatValue(seat?.seat_heat)} / C ${formatValue(seat?.seat_cool)} / M ${formatValue(seat?.massage)}`}
    />
  );
}

export default function VehicleStatus({ state, driverId, onDriverIdChange, vehicleStates = [], agentSnapshot, onViewMemory }) {
  const data = normalizeVehicleState(state);
  const snapshot = agentSnapshot || {};
  const compactTurn = compactStatuses.has(snapshot.status);
  const selectedTools = compactTurn ? [] : snapshot.selectedTools || [];
  const climate = data.climate;
  const windows = data.windows;
  const doorsLocked = data.doors?.locked;

  return (
    <Card className="shrink-0 overflow-hidden">
      <CardHeader className="p-4 pb-3">
        <div className="flex items-start justify-between gap-3">
          <div className="min-w-0">
            <CardTitle className="flex items-center gap-2 text-base">
              <CarFront className="h-5 w-5 text-blue-600" />
              Thông tin Xe
            </CardTitle>
            <CardDescription className="mt-1 leading-5">Dữ liệu xe tại thời điểm tương tác</CardDescription>
          </div>
          <Badge variant={statusVariant[snapshot.status] || "secondary"} className="shrink-0">
            {snapshot.status || "sẵn sàng"}
          </Badge>
        </div>
      </CardHeader>

      <CardContent className="space-y-3 p-4 pt-0">
        <div className="rounded-sm border border-slate-200 bg-slate-50 p-3 shadow-sm">
          <label className="mb-1.5 flex items-center gap-1.5 text-[11px] font-semibold uppercase text-slate-500" htmlFor="driver-id">
            <UserRound className="h-3.5 w-3.5" />
            Hồ sơ thiết lập
          </label>
          <div className="flex items-center gap-2">
            <select
              id="driver-id"
              value={driverId}
              onChange={(event) => onDriverIdChange(event.target.value)}
              className="h-8 w-full rounded-md border border-slate-200 bg-white px-3 text-xs font-medium text-slate-900 shadow-sm outline-none transition-colors focus:border-blue-500 focus:ring-1 focus:ring-blue-500"
            >
              {vehicleStates.length ? null : <option value={driverId}>{driverId}</option>}
              {vehicleStates.map((vehicleState) => (
                <option key={vehicleState.state_id} value={vehicleState.state_id}>
                  {vehicleState.state_id}
                </option>
              ))}
            </select>
            <button
              onClick={onViewMemory}
              title="Xem trí nhớ của Agent về tài xế này"
              className="flex h-8 w-8 shrink-0 items-center justify-center rounded-md border border-slate-200 bg-white text-slate-600 shadow-sm transition-all hover:bg-slate-50 hover:text-indigo-600 focus:outline-none focus:ring-1 focus:ring-indigo-500"
            >
              <Brain className="h-4 w-4" />
            </button>
          </div>
        </div>

        <div className="grid grid-cols-2 gap-2">
          <SummaryTile icon={BatteryCharging} label="Pin" value={formatPercent(data.battery)} helper="SOC" className="bg-emerald-100 text-emerald-700" />
          <SummaryTile icon={Gauge} label="Phạm vi" value={`${formatValue(data.range)} km`} helper="Ước lượng" className="bg-blue-100 text-blue-700" />
          <SummaryTile icon={Thermometer} label="Nhiệt độ" value={formatTemp(climate.temp_driver)} helper={`Phụ ${formatTemp(climate.temp_passenger)}`} className="bg-orange-100 text-orange-700" />
          <SummaryTile icon={doorsLocked ? Lock : Unlock} label="Cửa xe" value={doorsLocked ? "Đã khóa" : "Mở khóa"} helper={data.stateId} className={doorsLocked ? "bg-emerald-100 text-emerald-700" : "bg-red-100 text-red-700"} />
        </div>

        {!compactTurn ? (
          <>
            <InfoSection icon={Fan} title="Điều hòa">
              <InfoItem label="AC" value={formatBool(climate.ac_on)} />
              <InfoItem label="Mức quạt" value={formatValue(climate.fan_speed)} />
              <InfoItem label="Hướng gió" value={formatValue(climate.fan_direction)} />
              <InfoItem label="Sấy kính" value={formatBool(climate.defrost)} />
              <InfoItem label="Lấy gió trong" value={formatBool(climate.recirculation)} />
              <InfoItem label="Sưởi vô lăng" value={formatBool(climate.steering_heat)} />
            </InfoSection>

            <InfoSection icon={PanelTopOpen} title="Thân vỏ & Cửa sổ">
              <InfoItem label="Kính tài xế" value={formatPercent(windows.driver)} />
              <InfoItem label="Kính phụ" value={formatPercent(windows.passenger)} />
              <InfoItem label="Kính sau T" value={formatPercent(windows.rear_left)} />
              <InfoItem label="Kính sau P" value={formatPercent(windows.rear_right)} />
              <InfoItem label="Cửa sổ trời" value={formatPercent(data.body?.sunroof)} />
              <InfoItem label="Rèm che nắng" value={formatPercent(windows.sunroof_shade)} />
              <InfoItem label="Gương Trái/Phải" value={`${data.body?.mirrors?.left} / ${data.body?.mirrors?.right}`} />
              <InfoItem label="Cốp/Cổng sạc" value={`${data.body?.trunk} / ${data.body?.charge_port}`} />
            </InfoSection>

            <InfoSection icon={Armchair} title="Ghế ngồi">
              <SeatItem label="Tài xế" seat={data.seats?.driver} />
              <SeatItem label="Ghế phụ" seat={data.seats?.passenger} />
              <SeatItem label="Sau trái" seat={data.seats?.rear_left} />
              <SeatItem label="Sau phải" seat={data.seats?.rear_right} />
            </InfoSection>

            <InfoSection icon={Lightbulb} title="Đèn & Màn hình">
              <InfoItem label="Đèn viền" value={formatValue(data.lights?.ambient)} />
              <InfoItem label="Đèn trần" value={formatValue(data.lights?.cabin_light)} />
              <InfoItem label="Đèn pha" value={formatValue(data.lights?.headlight)} />
              <InfoItem label="Đèn gầm" value={formatValue(data.lights?.fog_light)} />
              <InfoItem label="Màn hình" value={formatPercent(data.display?.brightness)} />
              <InfoItem label="Nguồn cấp" value={data.source || "runtime"} />
            </InfoSection>

            <InfoSection icon={Wind} title="Lái & Tiện ích">
              <InfoItem label="Chế độ lái" value={formatValue(data.drive?.drive_mode)} />
              <InfoItem label="Phanh tái sinh" value={formatValue(data.drive?.regen_brake)} />
              <InfoItem label="Trợ lái ADAS" value={formatValue(data.drive?.adas_settings)} />
              <InfoItem label="Nước hoa" value={formatValue(data.comfort?.perfume_diffuser)} />
              <InfoItem label="Riêng tư" value={formatBool(data.comfort?.privacy_mode)} />
              <InfoItem label="Phiên (Thread)" value={snapshot.threadId || "Mới"} />
            </InfoSection>
          </>
        ) : null}

        <section className="rounded-sm border border-slate-200 bg-white p-3 shadow-sm">
          <div className="mb-2 flex items-center gap-2 text-xs font-bold uppercase text-slate-500">
            <ShieldCheck className="h-3.5 w-3.5 text-slate-400" />
            Tác tử Agent
          </div>
          <div className="grid grid-cols-2 gap-2">
            <InfoItem label="Quyết định" value={snapshot.decision || "Không"} />
            <InfoItem label="Trạng thái" value={data.stateId || "Không rõ"} />
          </div>
          {compactTurn ? (
            <div className="mt-2 rounded-md bg-slate-50 px-2.5 py-2 text-xs font-medium leading-5 text-slate-600">
              {snapshot.message || "Không có công cụ xe nào được gọi trong lượt này."}
            </div>
          ) : null}
          {!compactTurn ? <div className="mt-2 border-t border-slate-100 pt-2">
            <div className="mb-1.5 flex items-center gap-1.5 text-[11px] font-semibold uppercase text-slate-500">
              <Sparkles className="h-3.5 w-3.5" />
              Công cụ đã chọn
            </div>
            <div className="flex flex-wrap gap-1.5">
              {selectedTools.length ? (
                selectedTools.map((tool) => (
                  <Badge key={tool} variant="secondary" className="border-slate-200 bg-white px-1.5 py-0 text-[10px] shadow-sm">
                    {tool}
                  </Badge>
                ))
              ) : (
                <span className="text-[11px] italic text-slate-400">None</span>
              )}
            </div>
          </div> : null}
        </section>
      </CardContent>
    </Card>
  );
}
