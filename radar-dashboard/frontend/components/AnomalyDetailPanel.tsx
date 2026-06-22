import type { AnomalyEventDetail, SeverityLevel } from "@/types";

interface AnomalyDetailPanelProps {
  event: AnomalyEventDetail;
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
    <span className={`text-xs font-semibold px-2.5 py-1 rounded-full ${cls}`}>
      {(severity || "normal").charAt(0).toUpperCase() + (severity || "normal").slice(1)}
    </span>
  );
}

export default function AnomalyDetailPanel({ event }: AnomalyDetailPanelProps) {
  const rows = [
    { label: "Event Code", value: event.event_code },
    { label: "Status", value: event.status },
    { label: "Start Time", value: event.start_time ? new Date(event.start_time).toLocaleString() : "N/A" },
    { label: "End Time", value: event.end_time ? new Date(event.end_time).toLocaleString() : "N/A" },
    { label: "Peak Time", value: event.peak_time ? new Date(event.peak_time).toLocaleString() : "N/A" },
    { label: "Max Anomaly Ratio", value: event.max_anomaly_ratio != null ? `${event.max_anomaly_ratio.toFixed(2)}%` : "N/A" },
    { label: "Mean Anomaly Ratio", value: event.mean_anomaly_ratio != null ? `${event.mean_anomaly_ratio.toFixed(2)}%` : "N/A" },
    { label: "Max Reconstruction Error", value: event.max_reconstruction_error != null ? event.max_reconstruction_error.toFixed(2) : "N/A" },
  ];

  return (
    <div className="bg-white rounded-xl border border-slate-200 p-6 shadow-sm">
      <div className="flex items-center justify-between mb-6">
        <div>
          <h3 className="text-base font-semibold text-slate-700">Anomaly Event Detail</h3>
          {event.equipment && (
            <p className="text-xs text-slate-400 mt-1">
              {event.equipment.equipment_name} ({event.equipment.equipment_code})
            </p>
          )}
        </div>
        <SeverityBadge severity={event.severity} />
      </div>

      <div className="grid grid-cols-1 sm:grid-cols-2 gap-x-8 gap-y-3">
        {rows.map((row) => (
          <div key={row.label} className="flex justify-between py-2 border-b border-slate-50">
            <span className="text-sm text-slate-500">{row.label}</span>
            <span className="text-sm font-medium text-slate-800">{row.value}</span>
          </div>
        ))}
      </div>

      {/* Sensor Snapshot */}
      {event.sensor_snapshot && (
        <div className="mt-6">
          <h4 className="text-sm font-semibold text-slate-600 mb-3">Sensor Snapshot</h4>
          <div className="grid grid-cols-2 sm:grid-cols-4 gap-3">
            {Object.entries(event.sensor_snapshot)
              .filter(([key]) => key !== "timestamp")
              .map(([key, value]) => (
                <div key={key} className="bg-slate-50 rounded-lg p-3">
                  <p className="text-xs text-slate-400">{key}</p>
                  <p className="text-sm font-bold text-slate-700 mt-0.5">
                    {value != null ? Number(value).toFixed(4) : "N/A"}
                  </p>
                </div>
              ))}
          </div>
        </div>
      )}

      {/* Status indicators */}
      <div className="flex items-center gap-4 mt-6 pt-4 border-t border-slate-100">
        <span className={`text-xs font-medium px-2.5 py-1 rounded-full ${
          event.is_email_sent ? "bg-emerald-100 text-emerald-700" : "bg-slate-100 text-slate-500"
        }`}>
          Email: {event.is_email_sent ? "Sent" : "Not Sent"}
        </span>
        <span className={`text-xs font-medium px-2.5 py-1 rounded-full ${
          event.is_pdf_generated ? "bg-emerald-100 text-emerald-700" : "bg-slate-100 text-slate-500"
        }`}>
          PDF: {event.is_pdf_generated ? "Generated" : "Not Generated"}
        </span>
      </div>
    </div>
  );
}
