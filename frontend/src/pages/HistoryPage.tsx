import { useEffect, useState } from "react";
import { Download, FileClock, Eye } from "lucide-react";
import { api } from "../services/api";
import type { Fusion } from "../types";

export default function HistoryPage({ onSelect }: { onSelect: (fusion: Fusion) => void }) {
  const [fusions, setFusions] = useState<Fusion[]>([]);
  const [error, setError] = useState("");
  useEffect(() => {
    api.history().then(setFusions).catch((exception) => setError(exception.message));
  }, []);
  return (
    <div className="space-y-5">
      <div>
        <h2 className="text-lg font-bold text-cio-dark">Historique des fusions</h2>
        <p className="text-sm text-slate-500">Retrouvez les classeurs générés et téléchargez-les à nouveau.</p>
      </div>
      {error && <p className="rounded-xl bg-red-50 p-3 text-sm text-red-700">{error}</p>}
      <div className="cio-card divide-y divide-slate-100">
        {fusions.map((fusion) => (
          <div key={fusion.id} className="flex flex-wrap items-center gap-4 p-4">
            <div className="rounded-xl bg-blue-50 p-2.5 text-cio-blue"><FileClock size={22} /></div>
            <div className="min-w-0 flex-1">
              <div className="truncate text-sm font-bold text-slate-800">{fusion.filename}</div>
              <div className="mt-1 text-xs text-slate-500">{new Date(fusion.created_at).toLocaleString("fr-FR")} · {fusion.school_year} · {fusion.summary.establishments} établissement(s)</div>
            </div>
            <button className="cio-button-secondary" onClick={() => onSelect(fusion)}><Eye size={16} /> Consulter</button>
            <a className="cio-button-primary" href={api.downloadUrl(fusion.id)} download><Download size={16} /> Excel</a>
          </div>
        ))}
        {!fusions.length && <div className="p-10 text-center text-sm text-slate-500">Aucune fusion enregistrée.</div>}
      </div>
    </div>
  );
}
