import { useEffect, useMemo, useState } from "react";
import Spreadsheet from "react-spreadsheet";
import { HyperFormula } from "hyperformula";
import { Download, Search, Sheet, ZoomIn, ZoomOut } from "lucide-react";
import { api } from "../services/api";
import type { SheetInfo } from "../types";

function columnLabel(index: number): string {
  let label = "";
  let value = index + 1;
  while (value > 0) {
    value -= 1;
    label = String.fromCharCode(65 + (value % 26)) + label;
    value = Math.floor(value / 26);
  }
  return label;
}

export default function ExcelViewer({ fusionId }: { fusionId: string }) {
  const [sheets, setSheets] = useState<SheetInfo[]>([]);
  const [selected, setSelected] = useState("");
  const [data, setData] = useState<any[][]>([]);
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState("");
  const [search, setSearch] = useState("");
  const [zoom, setZoom] = useState(85);

  useEffect(() => {
    api.sheets(fusionId).then((items) => {
      setSheets(items);
      if (items.length) setSelected(items[0].name);
    }).catch((exception) => setError(exception.message));
  }, [fusionId]);

  useEffect(() => {
    if (!selected) return;
    let cancelled = false;
    setLoading(true);
    setError("");
    async function load() {
      try {
        const first = await api.preview(fusionId, selected, 0, 500);
        const rows = [...first.rows];
        for (let offset = 500; offset < first.total_rows; offset += 500) {
          const page = await api.preview(fusionId, selected, offset, 500);
          rows.push(...page.rows);
        }
        const width = first.column_count;
        const normalized = rows.map((row) => Array.from({ length: width }, (_, index) => row[index] ?? ""));
        let evaluated = normalized;
        try {
          const hf = HyperFormula.buildFromSheets({ [selected]: normalized }, { licenseKey: "gpl-v3" });
          const sheetId = hf.getSheetId(selected);
          evaluated = sheetId === undefined ? normalized : hf.getSheetValues(sheetId);
        } catch {
          evaluated = normalized;
        }
        if (!cancelled) setData(evaluated);
      } catch (exception) {
        if (!cancelled) setError(exception instanceof Error ? exception.message : "Impossible de charger la feuille.");
      } finally {
        if (!cancelled) setLoading(false);
      }
    }
    load();
    return () => { cancelled = true; };
  }, [fusionId, selected]);

  const visibleData = useMemo(() => {
    const term = search.trim().toLowerCase();
    if (!term) return data;
    return data.filter((row) => row.some((cell) => String(cell ?? "").toLowerCase().includes(term)));
  }, [data, search]);

  const width = data[0]?.length || sheets.find((item) => item.name === selected)?.columns || 0;
  return (
    <section className="cio-card overflow-hidden">
      <div className="flex flex-wrap items-center justify-between gap-3 border-b border-slate-200 p-4">
        <div className="flex items-center gap-2">
          <Sheet className="text-cio-green" size={20} />
          <div>
            <h2 className="text-sm font-bold text-cio-dark">Classeur fusionné</h2>
            <p className="text-xs text-slate-500">{sheets.length} feuilles · valeurs recalculées dans le navigateur</p>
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
        <div className="relative min-w-52 flex-1">
          <Search className="absolute left-3 top-2.5 text-slate-400" size={16} />
          <input className="cio-input pl-9" placeholder="Rechercher dans la feuille…" value={search} onChange={(event) => setSearch(event.target.value)} />
        </div>
        <div className="flex items-center gap-1 rounded-xl border border-slate-300 p-1">
          <button className="rounded-lg p-2 hover:bg-slate-100" onClick={() => setZoom((value) => Math.max(50, value - 10))}><ZoomOut size={16} /></button>
          <span className="w-12 text-center text-xs font-semibold">{zoom}%</span>
          <button className="rounded-lg p-2 hover:bg-slate-100" onClick={() => setZoom((value) => Math.min(150, value + 10))}><ZoomIn size={16} /></button>
        </div>
      </div>
      {error && <p className="m-4 rounded-xl bg-red-50 p-3 text-sm text-red-700">{error}</p>}
      {loading ? (
        <div className="p-10 text-center text-sm text-slate-500">Chargement de la feuille et calcul des formules…</div>
      ) : (
        <div className="spreadsheet-wrap max-h-[65vh] overflow-auto p-3" style={{ transform: `scale(${zoom / 100})`, transformOrigin: "top left", width: `${10000 / zoom}%` }}>
          <Spreadsheet
            data={visibleData}
            columnLabels={Array.from({ length: width }, (_, index) => columnLabel(index))}
            rowLabels={visibleData.map((_, index) => String(index + 1))}
            onChange={() => undefined}
          />
        </div>
      )}
      <div className="border-t border-slate-200 px-4 py-2 text-xs text-slate-500">
        {selected} · {visibleData.length} lignes affichées
      </div>
    </section>
  );
}
