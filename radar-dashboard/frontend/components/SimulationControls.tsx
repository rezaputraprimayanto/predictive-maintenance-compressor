"use client";

import { useState, useEffect } from "react";
import { api } from "@/lib/api";
import type { SimulationStatus } from "@/types";

export default function SimulationControls() {
  const [status, setStatus] = useState<SimulationStatus | null>(null);
  const [loading, setLoading] = useState(false);

  const fetchStatus = async () => {
    try {
      const data = await api.getSimulationStatus();
      setStatus(data);
    } catch {
      // silent
    }
  };

  useEffect(() => {
    fetchStatus();
    const interval = setInterval(fetchStatus, 5000);
    return () => clearInterval(interval);
  }, []);

  const handleStart = async () => {
    setLoading(true);
    try {
      const res = await api.startSimulation();
      if (res.status) setStatus(res.status);
    } finally {
      setLoading(false);
    }
  };

  const handlePause = async () => {
    setLoading(true);
    try {
      const res = await api.pauseSimulation();
      if (res.status) setStatus(res.status);
    } finally {
      setLoading(false);
    }
  };

  const handleReset = async () => {
    setLoading(true);
    try {
      const res = await api.resetSimulation();
      if (res.status) setStatus(res.status);
    } finally {
      setLoading(false);
    }
  };

  const isRunning = status?.is_running ?? false;

  return (
    <div className="flex items-center gap-2">
      <div className="flex items-center gap-1.5 mr-1">
        <span className={`w-2 h-2 rounded-full ${isRunning ? "bg-emerald-500 animate-pulse" : "bg-slate-300"}`} />
        <span className="text-xs text-slate-500 font-medium">
          {isRunning ? "Simulating" : "Paused"}
        </span>
        {status?.progress_percent != null && (
          <span className="text-xs text-slate-400">
            ({status.progress_percent.toFixed(1)}%)
          </span>
        )}
      </div>

      {!isRunning ? (
        <button
          onClick={handleStart}
          disabled={loading}
          className="px-2.5 py-1 text-xs font-medium bg-emerald-600 text-white rounded hover:bg-emerald-700 disabled:opacity-50 transition-colors"
        >
          Start
        </button>
      ) : (
        <button
          onClick={handlePause}
          disabled={loading}
          className="px-2.5 py-1 text-xs font-medium bg-amber-500 text-white rounded hover:bg-amber-600 disabled:opacity-50 transition-colors"
        >
          Pause
        </button>
      )}

      <button
        onClick={handleReset}
        disabled={loading}
        className="px-2.5 py-1 text-xs font-medium bg-slate-200 text-slate-600 rounded hover:bg-slate-300 disabled:opacity-50 transition-colors"
      >
        Reset
      </button>
    </div>
  );
}
