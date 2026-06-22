"use client";

import { useEffect, useState } from "react";
import { useParams } from "next/navigation";
import Link from "next/link";
import { api } from "@/lib/api";
import type { AnomalyEventDetail } from "@/types";
import AnomalyDetailPanel from "@/components/AnomalyDetailPanel";
import TopContributorsCard from "@/components/TopContributorsCard";
import RootCauseCard from "@/components/RootCauseCard";
import RecommendedActionsCard from "@/components/RecommendedActionsCard";
import EmailLogTable from "@/components/EmailLogTable";

export default function AnomalyDetailPage() {
  const params = useParams();
  const id = Number(params.id);
  const [event, setEvent] = useState<AnomalyEventDetail | null>(null);
  const [loading, setLoading] = useState(true);
  const [actionMsg, setActionMsg] = useState("");

  useEffect(() => {
    if (!id) return;
    const fetchData = async () => {
      try {
        const data = await api.getAnomalyDetail(id);
        setEvent(data);
      } catch {
        // silent
      } finally {
        setLoading(false);
      }
    };
    fetchData();
  }, [id]);

  const handleAcknowledge = async () => {
    try {
      const res = await api.acknowledgeAnomaly(id);
      setActionMsg(res.message);
      const data = await api.getAnomalyDetail(id);
      setEvent(data);
    } catch {
      setActionMsg("Failed to acknowledge event.");
    }
  };

  const handleResolve = async () => {
    try {
      const res = await api.resolveAnomaly(id);
      setActionMsg(res.message);
      const data = await api.getAnomalyDetail(id);
      setEvent(data);
    } catch {
      setActionMsg("Failed to resolve event.");
    }
  };

  const handleGeneratePdf = async () => {
    try {
      const res = await api.generateReport(id);
      setActionMsg(res.message);
      const data = await api.getAnomalyDetail(id);
      setEvent(data);
    } catch {
      setActionMsg("Failed to generate report.");
    }
  };

  const handleResendEmail = async () => {
    try {
      const res = await api.resendEmail(id);
      setActionMsg(res.message);
      const data = await api.getAnomalyDetail(id);
      setEvent(data);
    } catch {
      setActionMsg("Failed to resend email.");
    }
  };

  if (loading) {
    return (
      <div className="flex items-center justify-center h-64">
        <div className="text-sm text-slate-400">Loading anomaly detail...</div>
      </div>
    );
  }

  if (!event) {
    return (
      <div className="text-center py-16">
        <p className="text-slate-400 mb-4">Anomaly event not found.</p>
        <Link href="/anomalies" className="text-blue-600 hover:text-blue-800 text-sm font-medium">
          Back to Anomaly History
        </Link>
      </div>
    );
  }

  return (
    <div className="space-y-6">
      {/* Breadcrumb and Actions */}
      <div className="flex items-center justify-between">
        <div className="flex items-center gap-2 text-sm">
          <Link href="/anomalies" className="text-blue-600 hover:text-blue-800">
            Anomaly History
          </Link>
          <span className="text-slate-300">/</span>
          <span className="text-slate-600 font-medium">{event.event_code}</span>
        </div>

        <div className="flex items-center gap-2">
          {event.status === "active" && (
            <button
              onClick={handleAcknowledge}
              className="px-3 py-1.5 text-xs font-medium bg-amber-100 text-amber-700 rounded-lg hover:bg-amber-200 transition-colors"
            >
              Acknowledge
            </button>
          )}
          {event.status !== "resolved" && (
            <button
              onClick={handleResolve}
              className="px-3 py-1.5 text-xs font-medium bg-emerald-100 text-emerald-700 rounded-lg hover:bg-emerald-200 transition-colors"
            >
              Resolve
            </button>
          )}
          <button
            onClick={handleGeneratePdf}
            className="px-3 py-1.5 text-xs font-medium bg-slate-100 text-slate-700 rounded-lg hover:bg-slate-200 transition-colors"
          >
            Generate PDF
          </button>
          <button
            onClick={handleResendEmail}
            className="px-3 py-1.5 text-xs font-medium bg-blue-100 text-blue-700 rounded-lg hover:bg-blue-200 transition-colors"
          >
            Resend Email
          </button>
          {event.pdf_reports.length > 0 && (
            <button
              onClick={() => window.open(api.getReportDownloadUrl(event.pdf_reports[0].id), "_blank")}
              className="px-3 py-1.5 text-xs font-medium bg-blue-600 text-white rounded-lg hover:bg-blue-700 transition-colors"
            >
              Download PDF
            </button>
          )}
        </div>
      </div>

      {actionMsg && (
        <div className="bg-blue-50 border border-blue-200 text-blue-700 text-sm px-4 py-3 rounded-lg">
          {actionMsg}
        </div>
      )}

      {/* Event Detail */}
      <AnomalyDetailPanel event={event} />

      {/* Diagnosis Section */}
      <div className="grid grid-cols-1 lg:grid-cols-2 gap-6">
        <TopContributorsCard contributions={event.contributions} />
        <RootCauseCard diagnoses={event.diagnoses} />
      </div>

      <RecommendedActionsCard diagnoses={event.diagnoses} />

      {/* Email Log */}
      <EmailLogTable logs={event.email_logs} />
    </div>
  );
}
