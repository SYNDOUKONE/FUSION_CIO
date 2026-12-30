import { useState } from "react";
import { RefreshCw, School } from "lucide-react";
import { api } from "../services/api";
import type { Analysis } from "../types";

export default function AnalysisPage({ analyses, fileIds, onAnalyzed }: { analyses: Analysis[]; fileIds: string[]; onAnalyzed: () => void }) {
  const [loading, setLoading] = useState(false);
  async function analyze() {
    if (!fileIds.length) return;
    setLoading(true);
    try {
      await api.analyze(fileIds);
      onAnalyzed();
    } finally {
      setLoading(false);
    }
  }
  return (
    <div className="space-y-5">
      <div className="flex items-center justify-between">
        <div>
          <h2 className="text-lg font-bold text-cio-dark">Analyse des structures</h2>
          <p className="text-sm text-slate-500">Établissements, années scolaires, niveaux et disciplines détectés.</p>
        </div>
        <button className="cio-button-secondary" onClick={analyze} disabled={loading || !fileIds.length}><RefreshCw size={16} className={loading ? "animate-spin" : ""} /> Réanalyser</button>
      </div>
      <div className="grid gap-4 lg:grid-cols-2">
        {analyses.map((analysis) => {
          const establishment = analysis.establishment;
          const blocking = establishment.anomalies.filter((item) => item.blocking).length;
          return (
            <article key={analysis.file_id} className="cio-card p-5">
              <div className="flex items-start gap-3">
                <div className="rounded-xl bg-blue-50 p-2.5 text-cio-blue"><School size={22} /></div>
                <div className="min-w-0 flex-1">
                  <h3 className="font-bold text-cio-dark">{establishment.name}</h3>
                  <p className="mt-1 text-xs text-slate-500">{analysis.filename}</p>
                </div>
                <span className={`rounded-full px-2.5 py-1 text-xs font-semibold ${blocking ? "bg-red-50 text-red-700" : "bg-emerald-50 text-cio-green"}`}>{blocking ? `${blocking} bloquant(s)` : "Structure valide"}</span>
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
