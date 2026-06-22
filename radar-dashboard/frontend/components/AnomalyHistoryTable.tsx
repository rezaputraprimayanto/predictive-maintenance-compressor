"use client";

import Link from "next/link";
import type { AnomalyEvent } from "@/types";
import { api } from "@/lib/api";

interface AnomalyHistoryTableProps {
  data: AnomalyEvent[];
  onRefresh?: () => void;
}

function SeverityBadge({ severity }: { severity: string | null }) {
  const config: Record<string, string> = {
    normal: "bg-emerald-100 text-emerald-700",
    warning: "bg-amber-100 text-amber-700",
    anomaly: "bg-red-100 text-red-700",
    critical: "bg-red-200 text-red-800",
  };
  const cls = config[severity || "normal"] || config.normal;
  return (
    <span className={`text-xs font-semibold px-2 py-0.5 rounded-full ${cls}`}>
      {(severity || "normal").charAt(0).toUpperCase() + (severity || "normal").slice(1)}
    </span>
  );
}

function StatusDot({ sent }: { sent: boolean }) {
  return (
    <span className={`inline-flex items-center gap-1 text-xs ${sent ? "text-emerald-600" : "text-slate-400"}`}>
      <span className={`w-1.5 h-1.5 rounded-full ${sent ? "bg-emerald-500" : "bg-slate-300"}`} />
      {sent ? "Sent" : "Pending"}
    </span>
  );
}

export default function AnomalyHistoryTable({ data, onRefresh }: AnomalyHistoryTableProps) {
  const handleResendEmail = async (eventId: number) => {
    try {
      await api.resendEmail(eventId);
      onRefresh?.();
    } catch {
      // silent
    }
  };

  return (
    <div className="bg-white rounded-xl border border-slate-200 shadow-sm overflow-hidden">
      <div className="overflow-x-auto">
        <table className="w-full text-sm">
          <thead>
            <tr className="bg-slate-50 border-b border-slate-200">
              <th className="text-left py-3 px-4 font-semibold text-slate-600 text-xs">Time</th>
              <th className="text-left py-3 px-4 font-semibold text-slate-600 text-xs">Event Code</th>
              <th className="text-left py-3 px-4 font-semibold text-slate-600 text-xs">Anomaly Ratio</th>
              <th className="text-left py-3 px-4 font-semibold text-slate-600 text-xs">Severity</th>
              <th className="text-left py-3 px-4 font-semibold text-slate-600 text-xs">Top Variable</th>
              <th className="text-left py-3 px-4 font-semibold text-slate-600 text-xs">Email</th>
              <th className="text-left py-3 px-4 font-semibold text-slate-600 text-xs">PDF</th>
              <th className="text-left py-3 px-4 font-semibold text-slate-600 text-xs">Action</th>
            </tr>
          </thead>
          <tbody>
            {data.length === 0 && (
              <tr>
                <td colSpan={8} className="text-center py-12 text-slate-400">
                  No anomaly events detected yet.
                </td>
              </tr>
            )}
            {data.map((event) => (
              <tr key={event.id} className="border-b border-slate-100 hover:bg-slate-50/50 transition-colors">
                <td className="py-3 px-4 text-xs text-slate-600 whitespace-nowrap">
                  {event.start_time ? new Date(event.start_time).toLocaleString() : "N/A"}
                </td>
                <td className="py-3 px-4 text-xs font-mono text-slate-700">{event.event_code}</td>
                <td className="py-3 px-4 text-xs font-bold text-slate-800">
                  {event.max_anomaly_ratio != null ? `${event.max_anomaly_ratio.toFixed(1)}%` : "N/A"}
                </td>
                <td className="py-3 px-4">
                  <SeverityBadge severity={event.severity} />
                </td>
                <td className="py-3 px-4 text-xs text-slate-600">{event.top_variable || "N/A"}</td>
                <td className="py-3 px-4">
                  <StatusDot sent={event.is_email_sent} />
                </td>
                <td className="py-3 px-4">
                  <StatusDot sent={event.is_pdf_generated} />
                </td>
                <td className="py-3 px-4">
                  <div className="flex items-center gap-2">
                    <Link
                      href={`/anomalies/${event.id}`}
                      className="text-xs font-medium text-blue-600 hover:text-blue-800"
                    >
                      View
                    </Link>
                    {event.is_pdf_generated && (
                      <button
                        onClick={() => window.open(api.getReportDownloadUrl(event.id), "_blank")}
                        className="text-xs font-medium text-slate-500 hover:text-slate-700"
                      >
                        PDF
                      </button>
                    )}
                    <button
                      onClick={() => handleResendEmail(event.id)}
                      className="text-xs font-medium text-slate-500 hover:text-slate-700"
                    >
                      Resend
                    </button>
                  </div>
                </td>
              </tr>
            ))}
          </tbody>
        </table>
      </div>
    </div>
  );
}
