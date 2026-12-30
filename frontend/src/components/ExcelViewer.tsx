import { lazy, Suspense, useEffect, useState } from "react";
import { Download, Search, Sheet, ZoomIn, ZoomOut } from "lucide-react";
import { api } from "../services/api";
import type { SheetInfo } from "../types";
const UniverExcelViewer = lazy(() => import("./UniverExcelViewer"));

export default function ExcelViewer({ fusionId }: { fusionId: string }) {
  const [sheets, setSheets] = useState<SheetInfo[]>([]);
  const [selected, setSelected] = useState("");
  const [zoom, setZoom] = useState(85);
  const [searchInput, setSearchInput] = useState("");
  const [search, setSearch] = useState("");
  const [error, setError] = useState("");

  useEffect(() => {
    api.sheets(fusionId).then((items) => {
      setSheets(items);
      if (items.length) setSelected(items[0].name);
    }).catch((exception) => setError(exception.message));
  }, [fusionId]);

  return (
    <section className="cio-card overflow-hidden">
      <div className="flex flex-wrap items-center justify-between gap-3 border-b border-slate-200 p-4">
        <div className="flex items-center gap-2">
          <Sheet className="text-cio-green" size={20} />
          <div>
            <h2 className="text-sm font-bold text-cio-dark">Classeur fusionné</h2>
            <p className="text-xs text-slate-500">{sheets.length} feuilles · mise en forme Excel affichée dans Univer</p>
          </div>
        </div>
        <a className="cio-button-primary" href={api.downloadUrl(fusionId)} download>
          <Download size={17} /> TÉLÉCHARGER LE FICHIER FUSIONNÉ
        </a>
      </div>
      <div className="flex gap-1 overflow-x-auto border-b border-slate-200 bg-slate-50 px-3 py-2">
        {sheets.map((sheet) => (
          <button key={sheet.name} onClick={() => setSelected(sheet.name)} className={`whitespace-nowrap rounded-lg px-3 py-2 text-xs font-semibold ${selected === sheet.name ? "bg-cio-blue text-white" : "text-slate-600 hover:bg-white"}`}>
            {sheet.name}
          </button>
        ))}
      </div>
      <div className="flex flex-wrap items-center gap-3 border-b border-slate-200 p-3">
        <form className="flex min-w-72 flex-1 gap-2" onSubmit={(event) => { event.preventDefault(); setSearch(searchInput); }}>
          <div className="relative flex-1">
            <Search className="absolute left-3 top-2.5 text-slate-400" size={16} />
            <input className="cio-input pl-9" placeholder="Rechercher et surligner…" value={searchInput} onChange={(event) => setSearchInput(event.target.value)} />
          </div>
          <button className="cio-button-secondary" type="submit">Rechercher</button>
        </form>
        <div className="flex items-center gap-1 rounded-xl border border-slate-300 p-1">
          <button className="rounded-lg p-2 hover:bg-slate-100" onClick={() => setZoom((value) => Math.max(50, value - 10))}><ZoomOut size={16} /></button>
          <span className="w-12 text-center text-xs font-semibold">{zoom}%</span>
          <button className="rounded-lg p-2 hover:bg-slate-100" onClick={() => setZoom((value) => Math.min(150, value + 10))}><ZoomIn size={16} /></button>
        </div>
      </div>
      {error && <p className="m-4 rounded-xl bg-red-50 p-3 text-sm text-red-700">{error}</p>}
      {selected ? <Suspense fallback={<div className="p-10 text-center text-sm text-slate-500">Chargement du visualiseur…</div>}><UniverExcelViewer fusionId={fusionId} sheet={selected} zoom={zoom} search={search} /></Suspense> : <div className="p-10 text-center text-sm text-slate-500">Sélectionnez une feuille.</div>}
      <div className="border-t border-slate-200 px-4 py-2 text-xs text-slate-500">
        {selected} {search && `· surlignage : ${search}`}
      </div>
    </section>
  );
}
