import { useEffect, useState } from "react";
import { Bot, CheckCheck, CheckCircle2, ShieldCheck, Sparkles } from "lucide-react";
import { api } from "../services/api";
import type { Anomaly, ValidationResult } from "../types";

export default function ValidationPage({
  fileIds,
  validation,
  targetYear,
  onTargetYearChange,
  onValidation,
}: {
  fileIds: string[];
  validation: ValidationResult | null;
  targetYear: string;
  onTargetYearChange: (year: string) => void;
  onValidation: (result: ValidationResult) => void;
}) {
  const [resolutions, setResolutions] = useState<Record<string, boolean>>({});
  const [loading, setLoading] = useState(false);
  const [assistance, setAssistance] = useState<any[]>([]);
  const [aiMessage, setAiMessage] = useState("");
  const [error, setError] = useState("");

  useEffect(() => {
    setResolutions(Object.fromEntries((validation?.anomalies || []).filter((item) => item.resolved).map((item) => [item.id, true])));
  }, [validation]);

  async function validate() {
    setLoading(true);
    setError("");
    try {
      onValidation(await api.validate(fileIds, resolutions, targetYear));
    } catch (exception) {
      setError(exception instanceof Error ? exception.message : "Échec de la validation.");
    } finally {
      setLoading(false);
    }
  }

  async function assist() {
    if (!validation) return;
    setLoading(true);
    setError("");
    try {
      const selected = validation.anomalies.filter((item) => !item.resolved).slice(0, 10);
      const result = await api.assist(selected);
      setAssistance(result.assistance || []);
      setAiMessage(result.message || (result.ai_enabled ? "Assistant Gemini connecté." : "Assistance par règles métier active."));
    } catch (exception) {
      setError(exception instanceof Error ? exception.message : "Assistant indisponible.");
    } finally {
      setLoading(false);
    }
  }

  const anomalies = validation?.anomalies || [];
  const yearOptions = Array.from(new Set([...(validation?.detected_years || []), ...(targetYear ? [targetYear] : [])]));
  return (
    <div className="space-y-5">
      <div className="flex flex-wrap items-center justify-between gap-3">
        <div>
          <h2 className="text-lg font-bold text-cio-dark">Contrôle et validation des données</h2>
          <p className="text-sm text-slate-500">La fusion est bloquée tant qu’une anomalie bloquante n’est pas validée.</p>
        </div>
        <div className="flex gap-2">
          <button className="cio-button-secondary" onClick={assist} disabled={loading || !anomalies.length}><Bot size={17} /> Aide Gemini</button>
          <button className="cio-button-secondary" onClick={() => setResolutions(Object.fromEntries(anomalies.map((item) => [item.id, true])))} disabled={!anomalies.length}><CheckCheck size={17} /> Tout cocher</button>
          <button className="cio-button-primary" onClick={validate} disabled={loading || !fileIds.length}><ShieldCheck size={17} /> {loading ? "Contrôle…" : "Contrôler les données"}</button>
        </div>
      </div>
      <div className="cio-card flex flex-wrap items-center gap-4 p-4">
        <div className="min-w-56 flex-1">
          <label className="mb-2 block text-sm font-semibold text-slate-700">Année scolaire forcée</label>
          <select className="cio-input" value={targetYear} onChange={(event) => onTargetYearChange(event.target.value)}>
            {yearOptions.map((year) => <option key={year} value={year}>{year}</option>)}
          </select>
        </div>
        <p className="max-w-md text-xs text-slate-500">Cette année est appliquée à tous les fichiers importés. L’incohérence d’année est validée explicitement, sans modifier les fichiers sources.</p>
      </div>
      {error && <p className="rounded-xl bg-red-50 p-3 text-sm text-red-700">{error}</p>}
      {validation && (
        <div className="grid gap-4 sm:grid-cols-4">
          {[
            { label: "Total", value: validation.summary.total, color: "text-cio-blue" },
            { label: "Bloquantes", value: validation.summary.blocking, color: "text-red-600" },
            { label: "Avertissements", value: validation.summary.warnings, color: "text-amber-600" },
            { label: "Validées", value: validation.summary.resolved, color: "text-cio-green" },
          ].map((item) => <div key={item.label} className="cio-card p-4"><div className={`text-2xl font-black ${item.color}`}>{item.value}</div><div className="text-xs text-slate-500">{item.label}</div></div>)}
        </div>
      )}
      {aiMessage && <div className="flex items-center gap-2 rounded-xl bg-blue-50 p-3 text-sm text-cio-blue"><Sparkles size={18} />{aiMessage}</div>}
      {assistance.length > 0 && (
        <div className="grid gap-3 lg:grid-cols-2">
          {assistance.map((item) => (
            <div key={item.anomaly_id} className="rounded-xl border border-blue-100 bg-blue-50/50 p-4">
              <div className="text-xs font-bold uppercase tracking-wide text-cio-blue">Assistant</div>
              <p className="mt-2 text-sm text-slate-700">{item.explanation}</p>
              <p className="mt-2 text-sm font-semibold text-cio-green">{item.recommended_action}</p>
            </div>
          ))}
        </div>
      )}
      <div className="cio-card divide-y divide-slate-100">
        {anomalies.map((anomaly: Anomaly) => (
          <label key={anomaly.id} className="flex cursor-pointer items-start gap-3 p-4 hover:bg-slate-50">
            <input type="checkbox" className="mt-1 h-4 w-4 accent-emerald-600" checked={Boolean(resolutions[anomaly.id] ?? anomaly.resolved)} onChange={(event) => setResolutions((current) => ({ ...current, [anomaly.id]: event.target.checked }))} />
            <div className="min-w-0 flex-1">
              <div className="flex flex-wrap items-center gap-2">
                <span className={`rounded-full px-2 py-0.5 text-xs font-bold ${anomaly.blocking ? "bg-red-50 text-red-700" : "bg-amber-50 text-amber-700"}`}>{anomaly.blocking ? "Bloquant" : "Avertissement"}</span>
                <span className="text-xs text-slate-400">{anomaly.code}</span>
                {anomaly.establishment && <span className="text-xs font-semibold text-slate-600">{anomaly.establishment}</span>}
                {anomaly.level && <span className="text-xs text-slate-400">{anomaly.level}</span>}
              </div>
              <p className="mt-2 text-sm font-semibold text-slate-800">{anomaly.message}</p>
              <p className="mt-1 text-sm text-slate-500">{anomaly.suggestion}</p>
            </div>
            {(resolutions[anomaly.id] ?? anomaly.resolved) && <CheckCircle2 className="shrink-0 text-cio-green" size={19} />}
          </label>
        ))}
        {!anomalies.length && <div className="p-10 text-center text-sm text-slate-500">Lancez le contrôle pour détecter les anomalies.</div>}
      </div>
      {validation && (
        <div className={`rounded-xl p-4 text-sm font-semibold ${validation.can_fuse ? "bg-emerald-50 text-cio-green" : "bg-amber-50 text-amber-800"}`}>
          {validation.can_fuse ? "Les anomalies bloquantes sont validées : la fusion peut commencer." : "Des anomalies bloquantes restent à examiner ou à valider."}
        </div>
      )}
    </div>
  );
}
