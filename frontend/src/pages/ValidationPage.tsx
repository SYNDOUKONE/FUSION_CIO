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
  onFilesChanged,
}: {
  fileIds: string[];
  validation: ValidationResult | null;
  targetYear: string;
  onTargetYearChange: (year: string) => void;
  onValidation: (result: ValidationResult) => void;
  onFilesChanged: () => void;
}) {
  const [resolutions, setResolutions] = useState<Record<string, boolean>>({});
  const [loading, setLoading] = useState(false);
  const [assistance, setAssistance] = useState<any[]>([]);
  const [aiMessage, setAiMessage] = useState("");
  const [error, setError] = useState("");
  const [statusChoices, setStatusChoices] = useState<Record<string, "PUBLIC" | "PRIVÉ" | "">>({});
  const [correctionMessage, setCorrectionMessage] = useState("");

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
    const selected = validation.anomalies.filter((item) => !item.resolved).slice(0, 10);
    if (!selected.length) {
      setError("Aucune anomalie non validée à soumettre à Gemini.");
      return;
    }
    setLoading(true);
    setError("");
    try {
      const result = await api.assist(selected);
      setAssistance(result.assistance || []);
      setAiMessage(result.message || (result.ai_enabled ? "Assistant Gemini connecté." : "Assistance par règles métier active."));
    } catch (exception) {
      setError(exception instanceof Error ? exception.message : "Assistant indisponible.");
    } finally {
      setLoading(false);
    }
  }

  async function correctStatus(fileId: string, status: "PUBLIC" | "PRIVÉ") {
    setLoading(true);
    setError("");
    setCorrectionMessage("");
    try {
      await api.correctStatus(fileId, status);
      setCorrectionMessage(`Statut ${status === "PUBLIC" ? "Public" : "Privé"} appliqué à une copie. L’original est conservé ; lancez à nouveau le contrôle.`);
      setAssistance([]);
      onFilesChanged();
    } catch (exception) {
      setError(exception instanceof Error ? exception.message : "Échec de la correction.");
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
          <button className="cio-button-secondary" onClick={assist} disabled={loading || !anomalies.some((item) => !item.resolved)}><Bot size={17} /> Aide Gemini</button>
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
      {correctionMessage && <p className="rounded-xl bg-emerald-50 p-3 text-sm text-cio-green">{correctionMessage}</p>}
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
              {item.correction?.field === "status" && item.correction.value && (
                <button
                  className="cio-button-secondary mt-3"
                  disabled={loading}
                  onClick={() => {
                    const anomaly = anomalies.find((candidate) => candidate.id === item.anomaly_id);
                    if (anomaly?.file_id) correctStatus(anomaly.file_id, item.correction.value);
                  }}
                >
                  Appliquer Gemini à une copie
                </button>
              )}
            </div>
          ))}
        </div>
      )}
      {anomalies.some((item) => item.code === "MISSING_STATUS") && (
        <div className="cio-card space-y-3 p-4">
          <div>
            <h3 className="text-sm font-bold text-cio-dark">Correction du statut Public/Privé</h3>
            <p className="mt-1 text-xs text-slate-500">La correction est appliquée à une copie ; le fichier original reste intact.</p>
          </div>
          {anomalies.filter((item) => item.code === "MISSING_STATUS").map((anomaly) => {
            const choice = statusChoices[anomaly.file_id] || "";
            return (
              <div key={anomaly.id} className="rounded-xl border border-slate-200 p-3">
                <p className="text-sm font-semibold text-slate-700">{anomaly.establishment || anomaly.file_id}</p>
                <div className="mt-2 flex flex-wrap gap-2">
                  <select
                    className="cio-input max-w-52"
                    value={choice}
                    onChange={(event) => setStatusChoices((current) => ({ ...current, [anomaly.file_id]: event.target.value as "PUBLIC" | "PRIVÉ" | "" }))}
                  >
                    <option value="">Choisir le statut</option>
                    <option value="PUBLIC">Public</option>
                    <option value="PRIVÉ">Privé</option>
                  </select>
                  <button
                    className="cio-button-secondary"
                    disabled={loading || !choice}
                    onClick={() => {
                      if (choice) correctStatus(anomaly.file_id, choice);
                    }}
                  >
                    Corriger une copie
                  </button>
                </div>
              </div>
            );
          })}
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
