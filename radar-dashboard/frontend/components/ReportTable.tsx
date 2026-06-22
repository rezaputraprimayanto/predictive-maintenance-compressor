"use client";

import type { Report } from "@/types";
import { api } from "@/lib/api";

interface ReportTableProps {
  reports: Report[];
}

export default function ReportTable({ reports }: ReportTableProps) {
  return (
    <div className="bg-white rounded-xl border border-slate-200 shadow-sm overflow-hidden">
      <div className="overflow-x-auto">
        <table className="w-full text-sm">
          <thead>
            <tr className="bg-slate-50 border-b border-slate-200">
              <th className="text-left py-3 px-4 text-xs font-semibold text-slate-600">Report Code</th>
              <th className="text-left py-3 px-4 text-xs font-semibold text-slate-600">Event ID</th>
              <th className="text-left py-3 px-4 text-xs font-semibold text-slate-600">Generated At</th>
              <th className="text-left py-3 px-4 text-xs font-semibold text-slate-600">Email Attached</th>
              <th className="text-left py-3 px-4 text-xs font-semibold text-slate-600">Action</th>
            </tr>
          </thead>
          <tbody>
            {reports.length === 0 && (
              <tr>
                <td colSpan={5} className="text-center py-12 text-slate-400">
                  No reports generated yet.
                </td>
              </tr>
            )}
            {reports.map((report) => (
              <tr key={report.id} className="border-b border-slate-100 hover:bg-slate-50/50 transition-colors">
                <td className="py-3 px-4 text-xs font-mono text-slate-700">{report.report_code}</td>
                <td className="py-3 px-4 text-xs text-slate-600">{report.anomaly_event_id}</td>
                <td className="py-3 px-4 text-xs text-slate-500">
                  {report.generated_at ? new Date(report.generated_at).toLocaleString() : "N/A"}
                </td>
                <td className="py-3 px-4">
                  <span className={`text-xs font-medium px-2 py-0.5 rounded-full ${
                    report.is_email_attached
                      ? "bg-emerald-100 text-emerald-700"
                      : "bg-slate-100 text-slate-500"
                  }`}>
                    {report.is_email_attached ? "Yes" : "No"}
                  </span>
                </td>
                <td className="py-3 px-4">
                  <button
                    onClick={() => window.open(api.getReportDownloadUrl(report.id), "_blank")}
                    className="text-xs font-medium text-blue-600 hover:text-blue-800"
                  >
                    Download
                  </button>
                </td>
              </tr>
            ))}
          </tbody>
        </table>
      </div>
    </div>
  );
}
