"use client";

import {
  LineChart, Line, XAxis, YAxis, CartesianGrid, Tooltip,
  ResponsiveContainer,
} from "recharts";
import type { SensorGraphPoint } from "@/types";

interface SensorLineChartProps {
  title: string;
  data: SensorGraphPoint[];
  color?: string;
  unit?: string;
}

const sensorConfig: Record<string, { color: string; unit: string; label: string }> = {
  TP2: { color: "#3b82f6", unit: "bar", label: "TP2 - Compressor Pressure" },
  TP3: { color: "#8b5cf6", unit: "bar", label: "TP3 - Pneumatic Panel Pressure" },
  H1: { color: "#06b6d4", unit: "bar", label: "H1 - Pressure Switch" },
  DV_pressure: { color: "#f59e0b", unit: "bar", label: "DV Pressure - Discharge Valve" },
  Reservoirs: { color: "#10b981", unit: "bar", label: "Reservoirs - Air Tank Pressure" },
  Oil_temperature: { color: "#ef4444", unit: "C", label: "Oil Temperature" },
  Motor_current: { color: "#ec4899", unit: "A", label: "Motor Current" },
};

function formatTime(ts: any) {
  try {
    if (!ts) return "";
    const date = new Date(ts);
    if (isNaN(date.getTime())) return String(ts);
    return date.toLocaleTimeString([], { hour: "2-digit", minute: "2-digit" });
  } catch {
    return String(ts);
  }
}

export default function SensorLineChart({ title, data, color, unit }: SensorLineChartProps) {
  const config = sensorConfig[title] || { color: color || "#3b82f6", unit: unit || "", label: title };

  return (
    <div className="bg-white rounded-xl border border-slate-200 p-4 shadow-sm">
      <h4 className="text-sm font-semibold text-slate-700 mb-1">{config.label}</h4>
      <p className="text-xs text-slate-400 mb-3">{config.unit ? `Unit: ${config.unit}` : ""}</p>

      <div className="h-44">
        <ResponsiveContainer width="100%" height="100%" minWidth={1} minHeight={1}>
          <LineChart data={data} margin={{ top: 5, right: 5, left: -10, bottom: 5 }}>
            <CartesianGrid strokeDasharray="3 3" stroke="#f1f5f9" />
            <XAxis
              dataKey="timestamp"
              tickFormatter={formatTime}
              tick={{ fontSize: 10, fill: "#94a3b8" }}
              tickLine={false}
              axisLine={{ stroke: "#e2e8f0" }}
            />
            <YAxis
              tick={{ fontSize: 10, fill: "#94a3b8" }}
              tickLine={false}
              axisLine={{ stroke: "#e2e8f0" }}
              domain={["auto", "auto"]}
            />
            <Tooltip
              contentStyle={{
                backgroundColor: "#fff",
                border: "1px solid #e2e8f0",
                borderRadius: "8px",
                fontSize: "11px",
              }}
              labelFormatter={formatTime}
              formatter={(value: any) => [value != null ? Number(value).toFixed(4) : "N/A", config.label]}
            />
            <Line
              type="monotone"
              dataKey="value"
              stroke={config.color}
              strokeWidth={1.5}
              dot={false}
              activeDot={{ r: 3, fill: config.color, stroke: "#fff", strokeWidth: 2 }}
            />
          </LineChart>
        </ResponsiveContainer>
      </div>
    </div>
  );
}
