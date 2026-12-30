import { useEffect, useState } from "react";
import { RefreshCw, School } from "lucide-react";
import { api } from "../services/api";
import type { Analysis } from "../types";

type StatusChoice = "PUBLIC" | "PRIVÉ" | "";

function statusChoice(value: string | null | undefined): StatusChoice {
  const normalized = (value || "").toLowerCase();
  if (normalized.startsWith("publ")) return "PUBLIC";
  if (normalized.startsWith("priv")) return "PRIVÉ";
  return "";
}

export default function AnalysisPage({ analyses, fileIds, onAnalyzed }: { analyses: Analysis[]; fileIds: string[]; onAnalyzed: () => void }) {
  const [loading, setLoading] = useState(false);
  const [statusChoices, setStatusChoices] = useState<Record<string, StatusChoice>>({});
  const [nameChoices, setNameChoices] = useState<Record<string, string>>({});
  const [message, setMessage] = useState("");
  const [error, setError] = useState("");

  useEffect(() => {
    const statuses: Record<string, StatusChoice> = {};
    const names: Record<string, string> = {};
    analyses.forEach((analysis) => {
      statuses[analysis.file_id] = statusChoice(analysis.establishment.status);
      if (!analysis.establishment.name) names[analysis.file_id] = "";
    });
    setStatusChoices(statuses);
    setNameChoices(names);
  }, [analyses]);

  const statusComplete = fileIds.every((fileId) => Boolean(statusChoices[fileId]));
  const nameComplete = analyses
    .filter((analysis) => fileIds.includes(analysis.file_id))
    .every((analysis) => Boolean(analysis.establishment.name || nameChoices[analysis.file_id]?.trim()));

  async function analyze() {
    if (!fileIds.length) return;
    if (!statusComplete) {
      setError("Sélectionnez Public ou Privé pour chaque fichier avant de lancer l’analyse.");
      return;
    }
    if (!nameComplete) {
      setError("Renseignez le nom officiel de chaque établissement dont le nom est absent.");
      return;
    }
    const statuses = Object.fromEntries(fileIds.map((fileId) => [fileId, statusChoices[fileId] as "PUBLIC" | "PRIVÉ"]));
    const establishmentNames = Object.fromEntries(
      analyses
        .filter((analysis) => fileIds.includes(analysis.file_id) && !analysis.establishment.name)
        .map((analysis) => [analysis.file_id, nameChoices[analysis.file_id]?.trim() || ""]),
    );
    setLoading(true);
    setError("");
    setMessage("");
    try {
      await api.analyze(fileIds, statuses, establishmentNames);
      setMessage("Analyse terminée avec les statuts sélectionnés. Vous pouvez passer à la validation.");
      onAnalyzed();
    } catch (exception) {
      setError(exception instanceof Error ? exception.message : "Échec de l’analyse.");
    } finally {
      setLoading(false);
    }
  }

  return (
    <div className="space-y-5">
      <div className="flex flex-wrap items-center justify-between gap-3">
        <div>
          <h2 className="text-lg font-bold text-cio-dark">Analyse des structures</h2>
          <p className="text-sm text-slate-500">Sélectionnez le statut Public/Privé de chaque établissement avant la validation.</p>
        </div>
        <button
          className="cio-button-secondary"
          onClick={analyze}
          disabled={loading || !fileIds.length || !statusComplete || !nameComplete}
        >
          <RefreshCw size={16} className={loading ? "animate-spin" : ""} /> Analyser avec les statuts
        </button>
      </div>
      {(!statusComplete || !nameComplete) && fileIds.length > 0 && (
        <p className="rounded-xl bg-amber-50 p-3 text-sm text-amber-800">
          Les champs marqués d’un astérisque sont obligatoires. Les statuts déjà détectés sont préselectionnés.
        </p>
      )}
      {error && <p className="rounded-xl bg-red-50 p-3 text-sm text-red-700">{error}</p>}
      {message && <p className="rounded-xl bg-emerald-50 p-3 text-sm text-cio-green">{message}</p>}
      <div className="grid gap-4 lg:grid-cols-2">
        {analyses.map((analysis) => {
          const establishment = analysis.establishment;
          const blocking = establishment.anomalies.filter((item) => item.blocking).length;
          return (
            <article key={analysis.file_id} className="cio-card p-5">
              <div className="flex items-start gap-3">
                <div className="rounded-xl bg-blue-50 p-2.5 text-cio-blue"><School size={22} /></div>
                <div className="min-w-0 flex-1">
                  <h3 className="font-bold text-cio-dark">{establishment.name || "Nom d’établissement à renseigner"}</h3>
                  <p className="mt-1 text-xs text-slate-500">{analysis.filename}</p>
                </div>
                <span className={`rounded-full px-2.5 py-1 text-xs font-semibold ${blocking ? "bg-red-50 text-red-700" : "bg-emerald-50 text-cio-green"}`}>{blocking ? `${blocking} bloquant(s)` : "Structure valide"}</span>
              </div>
              <div className="mt-4 rounded-xl border border-slate-200 p-3">
                <label className="mb-1 block text-xs font-semibold text-slate-700" htmlFor={`status-${analysis.file_id}`}>
                  Statut Public/Privé <span className="text-red-600">*</span>
                </label>
                <select
                  id={`status-${analysis.file_id}`}
                  className="cio-input"
                  value={statusChoices[analysis.file_id] ?? ""}
                  onChange={(event) => setStatusChoices((current) => ({ ...current, [analysis.file_id]: event.target.value as StatusChoice }))}
                >
                  <option value="">Sélectionner Public ou Privé</option>
                  <option value="PUBLIC">Public</option>
                  <option value="PRIVÉ">Privé</option>
                </select>
                {!establishment.name && (
                  <div className="mt-3">
                    <label className="mb-1 block text-xs font-semibold text-slate-700" htmlFor={`name-${analysis.file_id}`}>
                      Nom officiel de l’établissement <span className="text-red-600">*</span>
                    </label>
                    <input
                      id={`name-${analysis.file_id}`}
                      className="cio-input"
                      value={nameChoices[analysis.file_id] ?? ""}
                      onChange={(event) => setNameChoices((current) => ({ ...current, [analysis.file_id]: event.target.value }))}
                      placeholder="Saisir le nom officiel"
                    />
                  </div>
                )}
              </div>
              <dl className="mt-4 grid grid-cols-2 gap-3 text-sm">
                <div className="rounded-xl bg-slate-50 p-3"><dt className="text-xs text-slate-500">Année</dt><dd className="mt-1 font-semibold">{establishment.school_year || "Non détectée"}</dd></div>
                <div className="rounded-xl bg-slate-50 p-3"><dt className="text-xs text-slate-500">Trimestre</dt><dd className="mt-1 font-semibold">{establishment.trimester || "Non détecté"}</dd></div>
                <div className="rounded-xl bg-slate-50 p-3"><dt className="text-xs text-slate-500">Niveaux</dt><dd className="mt-1 font-semibold">{analysis.detected.levels}</dd></div>
                <div className="rounded-xl bg-slate-50 p-3"><dt className="text-xs text-slate-500">Lignes disciplines</dt><dd className="mt-1 font-semibold">{analysis.detected.disciplines}</dd></div>
              </dl>
              <div className="mt-4">
                <div className="text-xs font-semibold uppercase tracking-wide text-slate-400">Feuilles détectées</div>
                <div className="mt-2 flex flex-wrap gap-2">{analysis.detected.sheet_names.map((name) => <span key={name} className="rounded-lg bg-slate-100 px-2 py-1 text-xs text-slate-600">{name}</span>)}</div>
              </div>
            </article>
          );
        })}
      </div>
      {!analyses.length && <div className="cio-card p-10 text-center text-sm text-slate-500">Importez et analysez des fichiers pour voir leurs structures.</div>}
    </div>
  );
}
