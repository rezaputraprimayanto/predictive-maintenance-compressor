import type { Diagnosis } from "@/types";

interface RootCauseCardProps {
  diagnoses: Diagnosis[];
}

export default function RootCauseCard({ diagnoses }: RootCauseCardProps) {
  if (diagnoses.length === 0) {
    return (
      <div className="bg-white rounded-xl border border-slate-200 p-5 shadow-sm">
        <h3 className="text-sm font-semibold text-slate-700 mb-3">Root Cause Analysis</h3>
        <p className="text-sm text-slate-400">No diagnosis available.</p>
      </div>
    );
  }

  return (
    <div className="bg-white rounded-xl border border-slate-200 p-5 shadow-sm">
      <h3 className="text-sm font-semibold text-slate-700 mb-4">Root Cause Analysis</h3>

      <div className="space-y-4">
        {diagnoses.map((d) => (
          <div key={d.id} className="border-l-4 border-blue-500 pl-4 py-2">
            <p className="text-sm font-medium text-slate-700">{d.probable_root_cause}</p>
            {d.confidence_level != null && (
              <div className="flex items-center gap-2 mt-2">
                <span className="text-xs text-slate-400">Confidence:</span>
                <div className="flex-1 max-w-32 h-1.5 bg-slate-100 rounded-full overflow-hidden">
                  <div
                    className="h-full bg-blue-500 rounded-full"
                    style={{ width: `${(d.confidence_level * 100).toFixed(0)}%` }}
                  />
                </div>
                <span className="text-xs font-medium text-slate-600">
                  {(d.confidence_level * 100).toFixed(0)}%
                </span>
              </div>
            )}
          </div>
        ))}
      </div>
    </div>
  );
}
