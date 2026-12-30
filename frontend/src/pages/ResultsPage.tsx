import { Sheet } from "lucide-react";
import ExcelViewer from "../components/ExcelViewer";
import type { Fusion } from "../types";

export default function ResultsPage({ fusion }: { fusion: Fusion | null }) {
  if (!fusion) {
    return (
      <div className="cio-card p-12 text-center">
        <Sheet className="mx-auto text-slate-300" size={42} />
        <h2 className="mt-4 text-lg font-bold text-cio-dark">Aucun classeur affiché</h2>
        <p className="mt-2 text-sm text-slate-500">Générez une fusion ou sélectionnez une opération dans l’historique.</p>
      </div>
    );
  }
  return (
    <div className="space-y-4">
      <div className="cio-card flex flex-wrap items-center justify-between gap-3 p-4">
        <div>
          <h2 className="font-bold text-cio-dark">{fusion.filename}</h2>
          <p className="mt-1 text-xs text-slate-500">{fusion.school_year} · {fusion.trimestre}er trimestre · {fusion.summary.establishments} établissement(s)</p>
        </div>
        <span className="rounded-full bg-emerald-50 px-3 py-1 text-xs font-semibold text-cio-green">Fusion générée</span>
      </div>
      <ExcelViewer fusionId={fusion.id} />
    </div>
  );
}
