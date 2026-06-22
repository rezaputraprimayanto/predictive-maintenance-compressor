"use client";

import { useEffect, useState } from "react";
import { api } from "@/lib/api";
import type { DashboardSummary, AnomalyTrendResponse, SeverityLevel } from "@/types";
import StatusCard from "@/components/StatusCard";
import MetricCard from "@/components/MetricCard";
import AnomalyRatioChart from "@/components/AnomalyRatioChart";

export default function DashboardPage() {
  const [summary, setSummary] = useState<DashboardSummary | null>(null);
  const [trend, setTrend] = useState<AnomalyTrendResponse | null>(null);
  const [loading, setLoading] = useState(true);

  const fetchData = async () => {
    try {
      const [s, t] = await Promise.all([
        api.getDashboardSummary(),
        api.getAnomalyTrend(1),
      ]);
      setSummary(s);
      setTrend(t);
    } catch {
      // silent
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    fetchData();
    const interval = setInterval(fetchData, 10000);
    return () => clearInterval(interval);
  }, []);

  if (loading || !summary) {
    return (
      <div className="flex items-center justify-center h-64">
        <div className="text-sm text-slate-400">Loading dashboard...</div>
      </div>
    );
  }

  return (
    <div className="space-y-6">
      <div>
        <h1 className="text-xl font-bold text-slate-800">Dashboard Overview</h1>
        <p className="text-sm text-slate-400 mt-1">Real-time predictive maintenance monitoring</p>
      </div>

      {/* Status Cards Grid */}
      <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-4 gap-4">
        <StatusCard
          title="System Status"
          value={summary.system_status.charAt(0).toUpperCase() + summary.system_status.slice(1)}
          status={summary.system_status as SeverityLevel}
          subtitle="Based on current anomaly ratio"
        />

        <MetricCard
          title="Current Anomaly Ratio"
          value={`${summary.current_anomaly_ratio.toFixed(1)}%`}
          icon={
            <svg className="w-5 h-5" fill="none" viewBox="0 0 24 24" stroke="currentColor" strokeWidth={1.5}>
              <path strokeLinecap="round" strokeLinejoin="round" d="M3 12h4l3-9 4 18 3-9h4" />
            </svg>
          }
        />

        <MetricCard
          title="Process Points"
          value={summary.process_points.toLocaleString()}
          icon={
            <svg className="w-5 h-5" fill="none" viewBox="0 0 24 24" stroke="currentColor" strokeWidth={1.5}>
              <path strokeLinecap="round" strokeLinejoin="round" d="M20.25 6.375c0 2.278-3.694 4.125-8.25 4.125S3.75 8.653 3.75 6.375m16.5 0c0-2.278-3.694-4.125-8.25-4.125S3.75 4.097 3.75 6.375m16.5 0v11.25c0 2.278-3.694 4.125-8.25 4.125s-8.25-1.847-8.25-4.125V6.375" />
            </svg>
          }
        />

        <MetricCard
          title="Anomalies Today"
          value={summary.detected_anomalies_today}
          icon={
            <svg className="w-5 h-5" fill="none" viewBox="0 0 24 24" stroke="currentColor" strokeWidth={1.5}>
              <path strokeLinecap="round" strokeLinejoin="round" d="M12 9v3.75m-9.303 3.376c-.866 1.5.217 3.374 1.948 3.374h14.71c1.73 0 2.813-1.874 1.948-3.374L13.949 3.378c-.866-1.5-3.032-1.5-3.898 0L2.697 16.126zM12 15.75h.007v.008H12v-.008z" />
            </svg>
          }
        />
      </div>

      <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-4 gap-4">
        <MetricCard
          title="Emails Sent Today"
          value={summary.emails_sent_today}
        />
        <MetricCard
          title="PDF Reports Generated"
          value={summary.pdf_reports_generated}
        />
        <MetricCard
          title="Last Alert Time"
          value={summary.last_alert_time ? new Date(summary.last_alert_time).toLocaleTimeString() : "None"}
        />
        <MetricCard
          title="Current Time"
          value={new Date(summary.current_time).toLocaleTimeString()}
        />
      </div>

      {/* Anomaly Ratio Chart */}
      {trend && trend.data.length > 0 && (
        <AnomalyRatioChart
          data={trend.data}
          currentRatio={trend.current_ratio}
          highestRatio={trend.highest_ratio}
        />
      )}
    </div>
  );
}
