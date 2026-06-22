"use client";

import { useEffect, useState } from "react";
import { api } from "@/lib/api";
import type { Report } from "@/types";
import ReportTable from "@/components/ReportTable";

export default function ReportsPage() {
  const [reports, setReports] = useState<Report[]>([]);
  const [loading, setLoading] = useState(true);

  const fetchData = async () => {
    try {
      const res = await api.getReports();
      setReports(res.data);
    } catch {
      // silent
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    fetchData();
    const interval = setInterval(fetchData, 30000);
    return () => clearInterval(interval);
  }, []);

  return (
    <div className="space-y-6">
      <div>
        <h1 className="text-xl font-bold text-slate-800">PDF Reports</h1>
        <p className="text-sm text-slate-400 mt-1">
          {reports.length} report{reports.length !== 1 ? "s" : ""} generated
        </p>
      </div>

      {loading ? (
        <div className="flex items-center justify-center h-64">
          <div className="text-sm text-slate-400">Loading reports...</div>
        </div>
      ) : (
        <ReportTable reports={reports} />
      )}
    </div>
  );
}
