"use client";

import { useEffect, useState } from "react";
import { api } from "@/lib/api";
import type { SettingsResponse } from "@/types";
import SettingsForm from "@/components/SettingsForm";

export default function SettingsPage() {
  const [data, setData] = useState<SettingsResponse | null>(null);
  const [loading, setLoading] = useState(true);

  const fetchData = async () => {
    try {
      const res = await api.getSettings();
      setData(res);
    } catch {
      // silent
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    fetchData();
  }, []);

  return (
    <div className="space-y-6">
      <div>
        <h1 className="text-xl font-bold text-slate-800">Settings</h1>
        <p className="text-sm text-slate-400 mt-1">Configure system parameters and notifications</p>
      </div>

      {loading ? (
        <div className="flex items-center justify-center h-64">
          <div className="text-sm text-slate-400">Loading settings...</div>
        </div>
      ) : data ? (
        <SettingsForm
          settings={data.settings}
          emailRecipients={data.email_recipients}
          divisions={data.divisions}
          onSaved={fetchData}
        />
      ) : (
        <div className="text-center py-16 text-slate-400">
          Failed to load settings.
        </div>
      )}
    </div>
  );
}
