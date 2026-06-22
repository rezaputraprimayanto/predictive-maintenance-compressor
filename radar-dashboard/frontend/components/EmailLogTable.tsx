import type { EmailLog } from "@/types";

interface EmailLogTableProps {
  logs: EmailLog[];
}

export default function EmailLogTable({ logs }: EmailLogTableProps) {
  return (
    <div className="bg-white rounded-xl border border-slate-200 p-5 shadow-sm">
      <h3 className="text-sm font-semibold text-slate-700 mb-4">Email Notification Log</h3>

      {logs.length === 0 ? (
        <p className="text-sm text-slate-400 py-4 text-center">No email notifications sent.</p>
      ) : (
        <div className="overflow-x-auto">
          <table className="w-full text-sm">
            <thead>
              <tr className="border-b border-slate-200">
                <th className="text-left py-2 px-3 text-xs font-semibold text-slate-500">Recipient</th>
                <th className="text-left py-2 px-3 text-xs font-semibold text-slate-500">Status</th>
                <th className="text-left py-2 px-3 text-xs font-semibold text-slate-500">Sent At</th>
                <th className="text-left py-2 px-3 text-xs font-semibold text-slate-500">Error</th>
              </tr>
            </thead>
            <tbody>
              {logs.map((log) => (
                <tr key={log.id} className="border-b border-slate-50">
                  <td className="py-2 px-3 text-xs text-slate-600">{log.recipient_email}</td>
                  <td className="py-2 px-3">
                    <span className={`text-xs font-medium px-2 py-0.5 rounded-full ${
                      log.status === "sent"
                        ? "bg-emerald-100 text-emerald-700"
                        : log.status === "failed"
                        ? "bg-red-100 text-red-700"
                        : "bg-slate-100 text-slate-500"
                    }`}>
                      {log.status}
                    </span>
                  </td>
                  <td className="py-2 px-3 text-xs text-slate-500">
                    {log.sent_at ? new Date(log.sent_at).toLocaleString() : "N/A"}
                  </td>
                  <td className="py-2 px-3 text-xs text-red-500 max-w-xs truncate">
                    {log.error_message || "-"}
                  </td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      )}
    </div>
  );
}
