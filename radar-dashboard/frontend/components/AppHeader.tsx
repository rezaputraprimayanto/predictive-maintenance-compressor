"use client";

import { useEffect, useState } from "react";
import type { SystemStatus, SimulationStatus } from "@/types";
import { api } from "@/lib/api";
import SimulationControls from "./SimulationControls";

export default function AppHeader() {
  const [status, setStatus] = useState<SystemStatus | null>(null);
  const [time, setTime] = useState("");

  useEffect(() => {
    setTime(new Date().toLocaleString());
    const fetchStatus = async () => {
      try {
        const data = await api.getCurrentStatus();
        setStatus(data);
      } catch {
        // silent fail on initial load
      }
    };

    fetchStatus();
    const interval = setInterval(() => {
      fetchStatus();
      setTime(new Date().toLocaleString());
    }, 10000);

    return () => clearInterval(interval);
  }, []);

  const modelBadge = status?.model_status === "loaded"
    ? { label: "Model Loaded", cls: "bg-emerald-100 text-emerald-700" }
    : { label: "Model Offline", cls: "bg-red-100 text-red-700" };

  const emailBadge = status?.email_enabled
    ? { label: "Email ON", cls: "bg-blue-100 text-blue-700" }
    : { label: "Email OFF", cls: "bg-slate-100 text-slate-500" };

  return (
    <header className="h-16 bg-white border-b border-slate-200 flex items-center justify-between px-6 sticky top-0 z-40">
      <div className="flex items-center gap-4">
        <div>
          <h2 className="text-base font-semibold text-slate-800">
            Predictive Maintenance Monitoring Dashboard
          </h2>
        </div>
      </div>

      <div className="flex items-center gap-3">
        <SimulationControls />

        <div className="h-8 w-px bg-slate-200" />

        <span className={`text-xs font-medium px-2.5 py-1 rounded-full ${modelBadge.cls}`}>
          {modelBadge.label}
        </span>
        <span className={`text-xs font-medium px-2.5 py-1 rounded-full ${emailBadge.cls}`}>
          {emailBadge.label}
        </span>

        <div className="h-8 w-px bg-slate-200" />

        <div className="text-right">
          <p className="text-xs text-slate-400">Current Time</p>
          <p className="text-xs font-medium text-slate-600">{time}</p>
        </div>

        {status?.last_detection_time && (
          <div className="text-right">
            <p className="text-xs text-slate-400">Last Detection</p>
            <p className="text-xs font-medium text-slate-600">
              {new Date(status.last_detection_time).toLocaleTimeString()}
            </p>
          </div>
        )}
      </div>
    </header>
  );
}
