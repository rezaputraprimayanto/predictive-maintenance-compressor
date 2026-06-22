"use client";

import { useEffect, useState } from "react";
import { api } from "@/lib/api";
import type { SensorGraphsResponse } from "@/types";
import AnomalyRatioChart from "@/components/AnomalyRatioChart";
import SensorGrid from "@/components/SensorGrid";

const timeRanges = [
  { label: "Last 1 hour", hours: 1 },
  { label: "Last 6 hours", hours: 6 },
  { label: "Last 24 hours", hours: 24 },
  { label: "Last 7 days", hours: 168 },
];

export default function MonitoringPage() {
  const [graphData, setGraphData] = useState<SensorGraphsResponse | null>(null);
  const [selectedRange, setSelectedRange] = useState(1);
  const [loading, setLoading] = useState(true);

  const fetchData = async () => {
    try {
      const data = await api.getSensorGraphs(selectedRange);
      setGraphData(data);
    } catch {
      // silent
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    setLoading(true);
    fetchData();
    const interval = setInterval(fetchData, 10000);
    return () => clearInterval(interval);
  }, [selectedRange]);

  return (
    <div className="space-y-6">
      <div className="flex items-center justify-between">
        <div>
          <h1 className="text-xl font-bold text-slate-800">Equipment Monitoring</h1>
          <p className="text-sm text-slate-400 mt-1">Real-time sensor data and anomaly detection</p>
        </div>

        <div className="flex items-center gap-1 bg-slate-100 rounded-lg p-1">
          {timeRanges.map((range) => (
            <button
              key={range.hours}
              onClick={() => setSelectedRange(range.hours)}
              className={`px-3 py-1.5 text-xs font-medium rounded-md transition-colors ${
                selectedRange === range.hours
                  ? "bg-white text-slate-800 shadow-sm"
                  : "text-slate-500 hover:text-slate-700"
              }`}
            >
              {range.label}
            </button>
          ))}
        </div>
      </div>

      {loading ? (
        <div className="flex items-center justify-center h-64">
          <div className="text-sm text-slate-400">Loading monitoring data...</div>
        </div>
      ) : graphData && graphData.sensors.length > 0 && graphData.sensors[0].data.length > 0 ? (
        <>
          {/* Anomaly Ratio Chart */}
          <AnomalyRatioChart
            data={graphData.anomaly_ratio}
            currentRatio={graphData.anomaly_ratio.length > 0 ? graphData.anomaly_ratio[graphData.anomaly_ratio.length - 1].anomaly_ratio : 0}
            highestRatio={graphData.anomaly_ratio.length > 0 ? Math.max(...graphData.anomaly_ratio.map((d) => d.anomaly_ratio)) : 0}
          />

          {/* Sensor Grid */}
          <SensorGrid sensors={graphData.sensors} />
        </>
      ) : (
        <div className="text-center py-16 text-slate-400">
          No sensor data available. Start the simulation to begin collecting data.
        </div>
      )}
    </div>
  );
}
