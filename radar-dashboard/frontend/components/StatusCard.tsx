import type { SeverityLevel } from "@/types";

interface StatusCardProps {
  title: string;
  value: string;
  status: SeverityLevel;
  subtitle?: string;
}

const statusConfig: Record<SeverityLevel, { bg: string; text: string; dot: string; label: string }> = {
  normal: { bg: "bg-emerald-50", text: "text-emerald-700", dot: "bg-emerald-500", label: "Normal" },
  warning: { bg: "bg-amber-50", text: "text-amber-700", dot: "bg-amber-500", label: "Warning" },
  anomaly: { bg: "bg-red-50", text: "text-red-700", dot: "bg-red-500", label: "Anomaly" },
  critical: { bg: "bg-red-100", text: "text-red-800", dot: "bg-red-700", label: "Critical" },
};

export default function StatusCard({ title, value, status, subtitle }: StatusCardProps) {
  const config = statusConfig[status] || statusConfig.normal;

  return (
    <div className="bg-white rounded-xl border border-slate-200 p-5 shadow-sm hover:shadow-md transition-shadow">
      <div className="flex items-center justify-between mb-3">
        <h3 className="text-sm font-medium text-slate-500">{title}</h3>
        <span className={`inline-flex items-center gap-1.5 text-xs font-semibold px-2.5 py-1 rounded-full ${config.bg} ${config.text}`}>
          <span className={`w-1.5 h-1.5 rounded-full ${config.dot}`} />
          {config.label}
        </span>
      </div>
      <p className="text-2xl font-bold text-slate-800">{value}</p>
      {subtitle && <p className="text-xs text-slate-400 mt-1">{subtitle}</p>}
    </div>
  );
}
