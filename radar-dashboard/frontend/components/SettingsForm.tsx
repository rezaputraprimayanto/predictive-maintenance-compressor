"use client";

import { useState } from "react";
import type { SettingItem, EmailRecipient, Division } from "@/types";
import { api } from "@/lib/api";

interface SettingsFormProps {
  settings: SettingItem[];
  emailRecipients: EmailRecipient[];
  divisions: Division[];
  onSaved?: () => void;
}

const settingLabels: Record<string, string> = {
  email_notification_enabled: "Email Notifications",
  pdf_report_enabled: "PDF Report Generation",
  email_cooldown_minutes: "Email Cooldown (minutes)",
  dashboard_refresh_seconds: "Dashboard Refresh (seconds)",
  model_inference_seconds: "Model Inference Interval (seconds)",
  anomaly_threshold: "Anomaly Threshold",
  anomaly_ratio_threshold: "Anomaly Ratio Threshold (%)",
  min_consecutive_anomaly: "Min Consecutive Anomalies",
  simulation_speed_multiplier: "Simulation Speed Multiplier",
  pdf_attach_to_email: "Attach PDF to Email",
};

export default function SettingsForm({ settings, emailRecipients, divisions, onSaved }: SettingsFormProps) {
  const [values, setValues] = useState<Record<string, string>>(
    Object.fromEntries(settings.map((s) => [s.setting_key, s.setting_value]))
  );
  const [recipients, setRecipients] = useState(emailRecipients);
  const [newRecipient, setNewRecipient] = useState({ name: "", email: "", division_id: 0 });
  const [saving, setSaving] = useState(false);
  const [message, setMessage] = useState("");

  const handleSave = async () => {
    setSaving(true);
    setMessage("");
    try {
      const settingItems = Object.entries(values).map(([key, value]) => {
        const orig = settings.find((s) => s.setting_key === key);
        return {
          setting_key: key,
          setting_value: value,
          setting_type: orig?.setting_type || "string",
        };
      });

      await api.updateSettings({ settings: settingItems });
      setMessage("Settings saved successfully.");
      onSaved?.();
    } catch {
      setMessage("Failed to save settings.");
    } finally {
      setSaving(false);
    }
  };

  const handleAddRecipient = async () => {
    if (!newRecipient.name || !newRecipient.email) return;
    try {
      await api.updateSettings({
        email_recipients: [{
          recipient_name: newRecipient.name,
          recipient_email: newRecipient.email,
          division_id: newRecipient.division_id || null,
          is_active: true,
        }],
      });
      setNewRecipient({ name: "", email: "", division_id: 0 });
      onSaved?.();
    } catch {
      // silent
    }
  };

  const handleDeleteRecipient = async (id: number) => {
    try {
      await api.updateSettings({
        email_recipients: [{ id, _delete: true }],
      });
      setRecipients(recipients.filter((r) => r.id !== id));
    } catch {
      // silent
    }
  };

  const renderInput = (key: string, type: string) => {
    const value = values[key] || "";

    if (type === "boolean") {
      return (
        <button
          type="button"
          onClick={() => setValues({ ...values, [key]: value === "true" ? "false" : "true" })}
          className={`relative w-11 h-6 rounded-full transition-colors ${
            value === "true" ? "bg-blue-600" : "bg-slate-300"
          }`}
        >
          <span
            className={`absolute top-0.5 left-0.5 w-5 h-5 bg-white rounded-full shadow transition-transform ${
              value === "true" ? "translate-x-5" : ""
            }`}
          />
        </button>
      );
    }

    return (
      <input
        type={type === "integer" || type === "float" ? "number" : "text"}
        value={value}
        onChange={(e) => setValues({ ...values, [key]: e.target.value })}
        step={type === "float" ? "0.1" : "1"}
        className="w-full max-w-xs px-3 py-2 text-sm border border-slate-200 rounded-lg focus:outline-none focus:ring-2 focus:ring-blue-500 focus:border-transparent"
      />
    );
  };

  return (
    <div className="space-y-6">
      {/* System Settings */}
      <div className="bg-white rounded-xl border border-slate-200 p-6 shadow-sm">
        <h3 className="text-base font-semibold text-slate-700 mb-6">System Settings</h3>

        <div className="space-y-5">
          {settings.map((s) => (
            <div key={s.setting_key} className="flex items-center justify-between py-2 border-b border-slate-50 last:border-0">
              <div>
                <p className="text-sm font-medium text-slate-700">
                  {settingLabels[s.setting_key] || s.setting_key}
                </p>
                {s.description && (
                  <p className="text-xs text-slate-400 mt-0.5">{s.description}</p>
                )}
              </div>
              {renderInput(s.setting_key, s.setting_type)}
            </div>
          ))}
        </div>

        <div className="mt-6 flex items-center gap-3">
          <button
            onClick={handleSave}
            disabled={saving}
            className="px-5 py-2 text-sm font-medium bg-blue-600 text-white rounded-lg hover:bg-blue-700 disabled:opacity-50 transition-colors"
          >
            {saving ? "Saving..." : "Save Settings"}
          </button>
          {message && (
            <span className={`text-sm ${message.includes("success") ? "text-emerald-600" : "text-red-600"}`}>
              {message}
            </span>
          )}
        </div>
      </div>

      {/* Email Recipients */}
      <div className="bg-white rounded-xl border border-slate-200 p-6 shadow-sm">
        <h3 className="text-base font-semibold text-slate-700 mb-4">Email Recipients</h3>

        <div className="space-y-2 mb-4">
          {recipients.map((r) => (
            <div key={r.id} className="flex items-center justify-between py-2 px-3 bg-slate-50 rounded-lg">
              <div>
                <span className="text-sm font-medium text-slate-700">{r.recipient_name}</span>
                <span className="text-xs text-slate-400 ml-2">{r.recipient_email}</span>
              </div>
              <button
                onClick={() => handleDeleteRecipient(r.id)}
                className="text-xs text-red-500 hover:text-red-700"
              >
                Remove
              </button>
            </div>
          ))}
          {recipients.length === 0 && (
            <p className="text-sm text-slate-400 py-2">No email recipients configured.</p>
          )}
        </div>

        <div className="flex items-end gap-3 pt-3 border-t border-slate-100">
          <div>
            <label className="text-xs text-slate-500 block mb-1">Name</label>
            <input
              type="text"
              value={newRecipient.name}
              onChange={(e) => setNewRecipient({ ...newRecipient, name: e.target.value })}
              className="px-3 py-2 text-sm border border-slate-200 rounded-lg focus:outline-none focus:ring-2 focus:ring-blue-500"
              placeholder="Recipient name"
            />
          </div>
          <div>
            <label className="text-xs text-slate-500 block mb-1">Email</label>
            <input
              type="email"
              value={newRecipient.email}
              onChange={(e) => setNewRecipient({ ...newRecipient, email: e.target.value })}
              className="px-3 py-2 text-sm border border-slate-200 rounded-lg focus:outline-none focus:ring-2 focus:ring-blue-500"
              placeholder="email@example.com"
            />
          </div>
          <div>
            <label className="text-xs text-slate-500 block mb-1">Division</label>
            <select
              value={newRecipient.division_id}
              onChange={(e) => setNewRecipient({ ...newRecipient, division_id: Number(e.target.value) })}
              className="px-3 py-2 text-sm border border-slate-200 rounded-lg focus:outline-none focus:ring-2 focus:ring-blue-500"
            >
              <option value={0}>Select division</option>
              {divisions.map((d) => (
                <option key={d.id} value={d.id}>{d.division_name}</option>
              ))}
            </select>
          </div>
          <button
            onClick={handleAddRecipient}
            className="px-4 py-2 text-sm font-medium bg-slate-800 text-white rounded-lg hover:bg-slate-900 transition-colors"
          >
            Add
          </button>
        </div>
      </div>
    </div>
  );
}
