"use client";

import { useState, useEffect } from "react";
import { Bot, Car, ChevronDown, ChevronRight, Menu } from "lucide-react";

import ChatInterface from "../components/ChatInterface";
import { fetchTools, fetchVehicleState } from "../lib/agentApi";
import VehicleStatus from "../components/VehicleStatus";
import { Button } from "../components/ui/button";
import { Tabs, TabsContent, TabsList, TabsTrigger } from "../components/ui/tabs";
import { Sheet, SheetContent, SheetTrigger } from "../components/ui/sheet";
import { Dialog, DialogContent, DialogHeader, DialogTitle, DialogDescription } from "../components/ui/dialog";
import { Loader2, Brain } from "lucide-react";

const welcomeMessage = {
  role: "assistant",
  content: "Đã sẵn sàng. Bạn muốn ra lệnh gì cho xe?",
  status: "idle",
};

const idleSnapshot = {
  status: "idle",
  decision: null,
  threadId: null,
  selectedTools: [],
};

const fallbackVehicleState = {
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
  windows: { driver: 0, passenger: 0, sunroof_shade: 0 },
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

function mapVehicleFixtureState(record) {
  return {
    stateId: record.state_id,
    battery: record.battery_soc,
    range: record.range_km,
    climate: record.climate || {},
    windows: record.windows || {},
    doors: record.doors || {},
    body: record.body || {},
    seats: record.seats || {},
    lights: record.lights || {},
    display: record.display || {},
    drive: record.drive || {},
    comfort: record.comfort || {},
    source: "vehicle_state.jsonl",
  };
}

const TOOL_RESULT_KEYS = {
  climate_control: ["status", "system", "device", "position", "set_value", "unit", "message"],
  battery_soc: ["status", "state_id", "battery_soc", "range_km", "message"],
  seat_control: ["status", "system", "device", "position", "set_value", "message"],
  body_control: ["status", "system", "device", "position", "set_value", "message"],
  light_control: ["status", "system", "device", "position", "set_value", "message"],
  display_control: ["status", "system", "device", "set_value", "message"],
  drive_system: ["status", "system", "device", "set_value", "message"],
  comfort_control: ["status", "system", "device", "set_value", "message"],
  media_control: ["status", "media_type", "command", "target", "value", "message"],
  navigation_route_planner: ["status", "route_id", "destination", "distance_km", "duration_minutes", "jam_factor"],
  navigation_poi_searcher: ["status", "search_center", "category", "radius_meters", "search_results"],
  traffic_monitor: ["status", "location", "average_speed_kph", "congestion_level", "incidents"],
  navigation_map_view: ["status", "location", "applied_settings"],
  saved_locations_manager: ["status", "action", "saved_places", "saved", "deleted_label"],
  weather_assistant: ["status", "location", "date", "condition", "temperature_c", "humidity_pct", "uv_index", "aqi"],
  web_search: ["status", "query", "results"],
  vehicle_troubleshooter_kb: ["status", "query", "troubleshoot_guide", "detected_error_code"],
  charging_reservation_system: ["status", "action", "station_id", "stations", "reservation_id", "message"],
  valet_guardian: ["status", "valet_mode", "speed_limit_enforced", "geofence_boundary_meters"],
  emergency_sos_trigger: ["status", "severity", "ambulance_dispatched", "medical_data_sent", "gps_coordinates", "time"]
};

export default function Home() {
  const [threadId, setThreadId] = useState(null);
  const [messages, setMessages] = useState([welcomeMessage]);
  const [latestResponse, setLatestResponse] = useState(null);
  const [agentSnapshot, setAgentSnapshot] = useState(idleSnapshot);
  const [driverId, setDriverId] = useState("driver_vs_001");
  const [isMemoryOpen, setIsMemoryOpen] = useState(false);
  const [memoryData, setMemoryData] = useState([]);
  const [isMemoryLoading, setIsMemoryLoading] = useState(false);
  const [uiSettings, setUiSettings] = useState({
    toolVisibility: {}, // e.g. { 'vehicle_control': { tool: true, args: true, results: true } }
    disabledTools: [],
  });
  
  const [expandedState, setExpandedState] = useState({});

  const toggleExpand = (toolName, section) => {
    setExpandedState(prev => ({
      ...prev,
      [toolName]: {
        ...prev[toolName],
        [section]: !prev[toolName]?.[section]
      }
    }));
  };

  const handleVisibilityChange = (toolName, field, subfield, value) => {
    setUiSettings(prev => {
      const currentToolVis = prev.toolVisibility[toolName] || { tool: true, args: true, results: true, argFields: {}, resultFields: {} };
      const nextDisabledTools =
        field === "tool" && !subfield
          ? value
            ? prev.disabledTools.filter((name) => name !== toolName)
            : Array.from(new Set([...prev.disabledTools, toolName]))
          : prev.disabledTools;
      if (subfield) {
        return {
          ...prev,
          disabledTools: nextDisabledTools,
          toolVisibility: {
            ...prev.toolVisibility,
            [toolName]: {
              ...currentToolVis,
              [field]: {
                ...(currentToolVis[field] || {}),
                [subfield]: value
              }
            }
          }
        };
      }
      return {
        ...prev,
        disabledTools: nextDisabledTools,
        toolVisibility: {
          ...prev.toolVisibility,
          [toolName]: {
            ...currentToolVis,
            [field]: value
          }
        }
      };
    });
  };
  const [allTools, setAllTools] = useState([]);
  const [toolsLoadError, setToolsLoadError] = useState("");
  const [vehicleState, setVehicleState] = useState(fallbackVehicleState);
  const [vehicleStateOptions, setVehicleStateOptions] = useState([]);

  useEffect(() => {
    fetchTools().then((res) => {
      if (res) {
        const toolsWithSchemas = res.schemas ? res.schemas : (res.tools || []).map(t => ({ function: { name: t, parameters: { properties: {} } } }));
        setAllTools(toolsWithSchemas);
        setToolsLoadError("");
      }
    }).catch(() => {
      setAllTools([]);
      setToolsLoadError("Backend API chưa kết nối. Khởi động server ở http://localhost:8000 để tải danh sách tools.");
    });
  }, []);

  useEffect(() => {
    let cancelled = false;

    fetchVehicleState()
      .then((res) => {
        if (!cancelled && res?.state) {
          const states = res.states || [res.state];
          setVehicleStateOptions(states);
          setDriverId(res.state.state_id || "driver_vs_001");
          setVehicleState(mapVehicleFixtureState(res.state));
        }
      })
      .catch(() => {
        if (!cancelled) {
          setVehicleStateOptions([]);
          setVehicleState(fallbackVehicleState);
        }
      });

    return () => {
      cancelled = true;
    };
  }, []);

  const fetchMemory = async (driverIdToFetch) => {
    setIsMemoryOpen(true);
    setIsMemoryLoading(true);
    try {
      const response = await fetch(`http://localhost:8000/api/memory?driver_id=${driverIdToFetch}`);
      if (response.ok) {
        const data = await response.json();
        setMemoryData(data.memories || []);
      } else {
        console.error("Failed to fetch memory");
        setMemoryData([]);
      }
    } catch (err) {
      console.error("Error fetching memory:", err);
      setMemoryData([]);
    } finally {
      setIsMemoryLoading(false);
    }
  };

  const resetChat = () => {
    setThreadId(null);
    setMessages([welcomeMessage]);
    setLatestResponse(null);
    setAgentSnapshot(idleSnapshot);
  };

  const handleDriverIdChange = (nextDriverId) => {
    setDriverId(nextDriverId);
    const nextState = vehicleStateOptions.find((record) => record.state_id === nextDriverId);
    if (nextState) {
      setVehicleState(mapVehicleFixtureState(nextState));
    }
    resetChat();
  };

  const handleVehicleStateChange = (updates) => {
    if (updates?.state_id) {
      setVehicleState(mapVehicleFixtureState(updates));
      setVehicleStateOptions((prev) =>
        prev.map((record) => (record.state_id === updates.state_id ? updates : record))
      );
      return;
    }
    setVehicleState((prev) => ({ ...prev, ...updates }));
  };

  const sidebarContent = (
    <Tabs defaultValue="vehicle" className="w-full flex flex-col h-full">
      <div className="shrink-0 pt-5 px-5">
        <TabsList className="w-full grid grid-cols-2 mb-4 rounded-sm bg-slate-200/50 p-1">
          <TabsTrigger value="vehicle" className="rounded-sm">Thông số xe</TabsTrigger>
          <TabsTrigger value="tools" className="rounded-sm">Danh sách tools</TabsTrigger>
        </TabsList>
      </div>
      <TabsContent value="vehicle" className="flex-1 overflow-y-auto px-5 pb-5 scrollbar-thin">
        <VehicleStatus
          state={vehicleState}
          driverId={driverId}
          onDriverIdChange={handleDriverIdChange}
          vehicleStates={vehicleStateOptions}
          agentSnapshot={agentSnapshot}
          onViewMemory={() => fetchMemory(driverId)}
        />
      </TabsContent>
      <TabsContent value="tools" className="flex-1 overflow-y-auto px-5 pb-5 scrollbar-thin">
        <div className="rounded-sm border border-slate-200 bg-white p-4 shadow-sm">
          <h3 className="mb-4 text-sm font-semibold text-slate-800">Cấu hình hiển thị theo công cụ</h3>
          <div className="space-y-4">
            {allTools.map((toolObj) => {
              const tool = toolObj.function.name;
              const argsKeys = Object.keys(toolObj.function.parameters?.properties || {});
              const resultKeys = TOOL_RESULT_KEYS[tool] || ["status", "message", "error"];
              const vis = uiSettings.toolVisibility[tool] || { tool: true, args: true, results: true, argFields: {}, resultFields: {} };
              const isExpandedArgs = expandedState[tool]?.args;
              const isExpandedResults = expandedState[tool]?.results;
              const isExpandedTool = expandedState[tool]?.root;
              
              return (
                <div key={tool} className="flex flex-col gap-2 border-b border-slate-100 pb-3 last:border-0 last:pb-0">
                  <div className="flex items-center gap-1">
                    <button 
                      onClick={() => toggleExpand(tool, 'root')}
                      className="flex items-center justify-center h-4 w-4 text-slate-500 hover:text-slate-700"
                    >
                      {isExpandedTool ? <ChevronDown className="h-4 w-4" /> : <ChevronRight className="h-4 w-4" />}
                    </button>
                    <label className="flex items-center gap-2 cursor-pointer w-full">
                      <input
                        type="checkbox"
                        checked={vis.tool}
                        onChange={(e) => handleVisibilityChange(tool, 'tool', null, e.target.checked)}
                        className="h-3.5 w-3.5 rounded border-slate-300 text-blue-600 focus:ring-blue-500"
                      />
                      <span className="text-sm font-semibold text-slate-700">{tool}</span>
                    </label>
                  </div>
                  
                  {isExpandedTool && (
                    <div className="flex flex-col gap-2 pl-6 border-l-2 border-slate-100 ml-2">
                    <div className="flex flex-col gap-1">
                      <div className="flex items-center gap-1">
                        <button 
                          onClick={() => toggleExpand(tool, 'args')}
                          className="flex items-center justify-center h-4 w-4 text-slate-500 hover:text-slate-700"
                        >
                          {isExpandedArgs ? <ChevronDown className="h-3.5 w-3.5" /> : <ChevronRight className="h-3.5 w-3.5" />}
                        </button>
                        <label className={`flex items-center gap-1.5 text-xs font-medium cursor-pointer ${!vis.tool ? 'opacity-50 text-slate-400' : 'text-slate-600'}`}>
                          <input
                            type="checkbox"
                            checked={vis.args}
                            onChange={(e) => handleVisibilityChange(tool, 'args', null, e.target.checked)}
                            className="h-3 w-3 rounded border-slate-300 text-blue-600 focus:ring-blue-500"
                            disabled={!vis.tool}
                          />
                          Args
                        </label>
                      </div>
                      {isExpandedArgs && (
                        <div className="flex flex-col gap-1 pl-5">
                          {argsKeys.map(argKey => {
                            const argSchema = toolObj.function.parameters?.properties?.[argKey] || {};
                            return (
                              <label key={`arg-${argKey}`} className={`flex items-start gap-2 text-[11px] cursor-pointer ${(!vis.tool || !vis.args) ? 'opacity-50 text-slate-400' : 'text-slate-500'} hover:bg-slate-50 p-1 rounded`}>
                                <input
                                  type="checkbox"
                                  checked={vis.argFields?.[argKey] ?? true}
                                  onChange={(e) => handleVisibilityChange(tool, 'argFields', argKey, e.target.checked)}
                                  className="h-3 w-3 mt-0.5 shrink-0 rounded border-slate-300 text-blue-600 focus:ring-blue-500"
                                  disabled={!vis.tool || !vis.args}
                                />
                                <div className="flex flex-col">
                                  <span className="font-medium">{argKey}</span>
                                  {argSchema.description && <span className="text-[9px] text-slate-400 leading-tight">{argSchema.description}</span>}
                                </div>
                              </label>
                            );
                          })}
                          {argsKeys.length === 0 && <span className="text-[10px] italic text-slate-400">Không có tham số</span>}
                        </div>
                      )}
                    </div>

                    <div className="flex flex-col gap-1">
                      <div className="flex items-center gap-1">
                        <button 
                          onClick={() => toggleExpand(tool, 'results')}
                          className="flex items-center justify-center h-4 w-4 text-slate-500 hover:text-slate-700"
                        >
                          {isExpandedResults ? <ChevronDown className="h-3.5 w-3.5" /> : <ChevronRight className="h-3.5 w-3.5" />}
                        </button>
                        <label className={`flex items-center gap-1.5 text-xs font-medium cursor-pointer ${!vis.tool ? 'opacity-50 text-slate-400' : 'text-slate-600'}`}>
                          <input
                            type="checkbox"
                            checked={vis.results}
                            onChange={(e) => handleVisibilityChange(tool, 'results', null, e.target.checked)}
                            className="h-3 w-3 rounded border-slate-300 text-blue-600 focus:ring-blue-500"
                            disabled={!vis.tool}
                          />
                          Results
                        </label>
                      </div>
                      {isExpandedResults && (
                        <div className="flex flex-col gap-1 pl-5">
                          {resultKeys.map(resKey => (
                            <label key={`res-${resKey}`} className={`flex items-center gap-2 text-[11px] cursor-pointer ${(!vis.tool || !vis.results) ? 'opacity-50 text-slate-400' : 'text-slate-500'} hover:bg-slate-50 p-1 rounded`}>
                              <input
                                type="checkbox"
                                checked={vis.resultFields?.[resKey] ?? true}
                                onChange={(e) => handleVisibilityChange(tool, 'resultFields', resKey, e.target.checked)}
                                className="h-3 w-3 rounded border-slate-300 text-blue-600 focus:ring-blue-500"
                                disabled={!vis.tool || !vis.results}
                              />
                              <span>{resKey}</span>
                            </label>
                          ))}
                        </div>
                      )}
                    </div>
                  </div>
                )}
              </div>
            );
          })}
          {toolsLoadError ? (
            <span className="block rounded-lg border border-amber-200 bg-amber-50 p-3 text-xs text-amber-800">
              {toolsLoadError}
            </span>
          ) : allTools.length === 0 ? (
            <span className="text-xs text-slate-500 italic">Loading tools...</span>
          ) : null}
        </div>
      </div>
    </TabsContent>
    </Tabs>
  );

  return (
    <main className="h-[100dvh] bg-white text-slate-950 overflow-hidden">
      <div className="flex h-full w-full">
        <section className="relative flex flex-1 flex-col min-w-0 h-full">
          <div className="absolute top-0 left-0 p-3 px-5 z-10 flex items-center justify-between bg-white/95 backdrop-blur-sm w-full border-b border-indigo-100 shadow-sm">
            <div className="flex items-center gap-2.5">
              <div className="flex h-10 w-10 items-center justify-center rounded-md bg-gradient-to-br from-indigo-500 to-blue-600 text-white shadow-md">
                <Car className="h-6 w-6" />
              </div>
              <span className="font-bold text-slate-800 text-lg tracking-tight">Car Agent</span>
            </div>
            <div className="flex items-center gap-2">
              <Button variant="outline" size="sm" onClick={resetChat} className="h-9 gap-1.5 text-xs font-semibold rounded-sm border-slate-200 hover:border-indigo-200 hover:bg-indigo-50 hover:text-indigo-700 transition-colors">
                <Bot className="h-4 w-4" />
                <span className="hidden sm:inline">Reset Chat</span>
              </Button>
              <Sheet>
                <SheetTrigger asChild>
                  <Button variant="outline" size="sm" className="h-8 w-8 p-0 xl:hidden">
                    <Menu className="h-4 w-4" />
                  </Button>
                </SheetTrigger>
                <SheetContent side="right" className="w-[320px] sm:w-[420px] p-0 border-l border-slate-200">
                  <div className="h-full flex flex-col bg-slate-50 overflow-hidden">
                    {sidebarContent}
                  </div>
                </SheetContent>
              </Sheet>
            </div>
          </div>

          <div className="flex-1 px-4 pb-4 pt-20 sm:px-6 lg:px-8 min-h-0 flex flex-col">
            <ChatInterface
              threadId={threadId}
              messages={messages}
              latestResponse={latestResponse}
              driverId={driverId}
              onDriverIdChange={handleDriverIdChange}
              onThreadIdChange={setThreadId}
              onMessagesChange={setMessages}
              onLatestResponseChange={setLatestResponse}
              onAgentUpdate={setAgentSnapshot}
              onVehicleStateChange={handleVehicleStateChange}
              uiSettings={uiSettings}
            />
          </div>
        </section>

        <aside className="w-[420px] h-full shrink-0 overflow-hidden border-l border-indigo-100 hidden xl:flex flex-col bg-slate-50/80">
          {sidebarContent}
        </aside>
      </div>

      <Dialog open={isMemoryOpen} onOpenChange={setIsMemoryOpen}>
        <DialogContent className="max-w-lg">
          <DialogHeader>
            <DialogTitle className="flex items-center gap-2">
              <Brain className="h-5 w-5 text-indigo-600" />
              Ký ức của tài xế: {driverId}
            </DialogTitle>
            <DialogDescription>
              Các thông tin sở thích, thói quen mà Agent đã học và ghi nhớ về tài xế này.
            </DialogDescription>
          </DialogHeader>
          <div className="mt-4 min-h-[100px] max-h-[60vh] overflow-y-auto pr-2">
            {isMemoryLoading ? (
              <div className="flex h-24 items-center justify-center text-indigo-600">
                <Loader2 className="h-6 w-6 animate-spin" />
              </div>
            ) : memoryData.length > 0 ? (
              <ul className="space-y-3">
                {memoryData.map((mem, i) => (
                  <li key={i} className="rounded-sm border border-slate-200 bg-slate-50 p-3 text-sm text-slate-700 shadow-sm leading-relaxed">
                    {mem}
                  </li>
                ))}
              </ul>
            ) : (
              <div className="flex h-24 items-center justify-center rounded-sm border border-dashed border-slate-300 bg-slate-50 text-sm text-slate-500">
                Agent chưa ghi nhớ thông tin đặc biệt nào.
              </div>
            )}
          </div>
        </DialogContent>
      </Dialog>
    </main>
  );
}
