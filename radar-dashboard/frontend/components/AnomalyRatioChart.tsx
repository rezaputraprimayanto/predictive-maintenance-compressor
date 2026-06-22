"use client";

import {
  LineChart, Line, XAxis, YAxis, CartesianGrid, Tooltip,
  ResponsiveContainer, ReferenceLine, Area, ComposedChart, Dot,
} from "recharts";
import type { AnomalyTrendPoint } from "@/types";

interface AnomalyRatioChartProps {
  data: AnomalyTrendPoint[];
  currentRatio?: number;
  highestRatio?: number;
}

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

export default function AnomalyRatioChart({ data, currentRatio, highestRatio }: AnomalyRatioChartProps) {
  return (
    <div className="bg-white rounded-xl border border-slate-200 p-5 shadow-sm">
      <div className="flex items-center justify-between mb-4">
        <div>
          <h3 className="text-sm font-semibold text-slate-700">Anomaly Ratio</h3>
          <p className="text-xs text-slate-400 mt-0.5">Reconstruction error relative to threshold</p>
        </div>
        <div className="flex items-center gap-4 text-xs">
          {currentRatio != null && (
            <div className="text-right">
              <span className="text-slate-400">Current</span>
              <p className={`font-bold ${currentRatio >= 100 ? "text-red-600" : "text-emerald-600"}`}>
                {currentRatio.toFixed(1)}%
              </p>
            </div>
          )}
          {highestRatio != null && (
            <div className="text-right">
              <span className="text-slate-400">Highest</span>
              <p className="font-bold text-slate-700">{highestRatio.toFixed(1)}%</p>
            </div>
          )}
        </div>
      </div>

      <div className="h-72">
        <ResponsiveContainer width="100%" height="100%" minWidth={1} minHeight={1}>
          <ComposedChart data={data} margin={{ top: 5, right: 10, left: 0, bottom: 5 }}>
            <defs>
              <linearGradient id="ratioGradient" x1="0" y1="0" x2="0" y2="1">
                <stop offset="5%" stopColor="#3b82f6" stopOpacity={0.15} />
                <stop offset="95%" stopColor="#3b82f6" stopOpacity={0.01} />
              </linearGradient>
            </defs>
            <CartesianGrid strokeDasharray="3 3" stroke="#f1f5f9" />
            <XAxis
              dataKey="timestamp"
              tickFormatter={formatTime}
              tick={{ fontSize: 11, fill: "#94a3b8" }}
              tickLine={false}
              axisLine={{ stroke: "#e2e8f0" }}
            />
            <YAxis
              tick={{ fontSize: 11, fill: "#94a3b8" }}
              tickLine={false}
              axisLine={{ stroke: "#e2e8f0" }}
              domain={[0, "auto"]}
            />
            <Tooltip
              contentStyle={{
                backgroundColor: "#fff",
                border: "1px solid #e2e8f0",
                borderRadius: "8px",
                fontSize: "12px",
                boxShadow: "0 4px 6px -1px rgba(0,0,0,0.1)",
              }}
              labelFormatter={formatTime}
              formatter={(value: any) => [value != null ? `${Number(value).toFixed(2)}%` : "N/A", "Anomaly Ratio"]}
            />
            <ReferenceLine
              y={100}
              stroke="#ef4444"
              strokeDasharray="6 4"
              strokeWidth={1.5}
              label={{
                value: "Threshold (100%)",
                position: "insideTopRight",
                fill: "#ef4444",
                fontSize: 11,
              }}
            />
            <Area
              type="monotone"
              dataKey="anomaly_ratio"
              fill="url(#ratioGradient)"
              stroke="none"
            />
            <Line
              type="monotone"
              dataKey="anomaly_ratio"
              stroke="#3b82f6"
              strokeWidth={2}
              dot={(props: Record<string, unknown>) => {
                const { cx, cy, payload } = props as { cx: number; cy: number; payload: AnomalyTrendPoint };
                if (payload?.is_anomaly) {
                  return <Dot cx={cx} cy={cy} r={4} fill="#ef4444" stroke="#fff" strokeWidth={2} />;
                }
                return <Dot cx={cx} cy={cy} r={0} fill="transparent" stroke="transparent" />;
              }}
              activeDot={{ r: 5, fill: "#3b82f6", stroke: "#fff", strokeWidth: 2 }}
            />
          </ComposedChart>
        </ResponsiveContainer>
      </div>

      <div className="flex items-center gap-6 mt-3 text-xs text-slate-400">
        <div className="flex items-center gap-1.5">
          <span className="w-3 h-0.5 bg-blue-500 rounded" />
          Anomaly Ratio
        </div>
        <div className="flex items-center gap-1.5">
          <span className="w-2 h-2 rounded-full bg-red-500" />
          Anomaly Point
        </div>
        <div className="flex items-center gap-1.5">
          <span className="w-3 h-0 border-t-2 border-dashed border-red-400" />
          Threshold
        </div>
      </div>
    </div>
  );
}
