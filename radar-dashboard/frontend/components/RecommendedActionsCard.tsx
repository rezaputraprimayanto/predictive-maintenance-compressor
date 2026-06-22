import type { Diagnosis } from "@/types";

interface RecommendedActionsCardProps {
  diagnoses: Diagnosis[];
}

export default function RecommendedActionsCard({ diagnoses }: RecommendedActionsCardProps) {
  if (diagnoses.length === 0) {
    return (
      <div className="bg-white rounded-xl border border-slate-200 p-5 shadow-sm">
        <h3 className="text-sm font-semibold text-slate-700 mb-3">Recommended Actions</h3>
        <p className="text-sm text-slate-400">No recommendations available.</p>
      </div>
    );
  }

  return (
    <div className="bg-white rounded-xl border border-slate-200 p-5 shadow-sm">
      <h3 className="text-sm font-semibold text-slate-700 mb-4">Recommended Corrective Actions</h3>

      <div className="space-y-3">
        {diagnoses.map((d, idx) => (
          <div key={d.id} className="flex gap-3 items-start">
            <span className="flex-shrink-0 w-6 h-6 rounded-full bg-blue-100 text-blue-700 flex items-center justify-center text-xs font-bold">
              {idx + 1}
            </span>
            <p className="text-sm text-slate-600 leading-relaxed">{d.recommended_action}</p>
          </div>
        ))}
      </div>
    </div>
  );
}
