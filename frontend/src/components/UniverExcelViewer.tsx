import { useEffect, useRef, useState } from "react";
import { createUniver, LocaleType } from "@univerjs/presets";
import { UniverSheetsCorePreset } from "@univerjs/preset-sheets-core";
import SheetsCoreFrFR from "@univerjs/preset-sheets-core/locales/fr-FR";
import "@univerjs/preset-sheets-core/lib/index.css";
import { api } from "../services/api";

function highlightMatches(snapshot: any, term: string) {
  const normalized = term.trim().toLowerCase();
  if (!normalized) return;
  const worksheet = snapshot.sheets[snapshot.sheetOrder[0]];
  let index = 0;
  for (const row of Object.values(worksheet.cellData || {}) as any[]) {
    for (const cell of Object.values(row) as any[]) {
      const text = String(cell.v ?? cell.f ?? "").toLowerCase();
      if (!text.includes(normalized)) continue;
      const base = typeof cell.s === "string" ? snapshot.styles[cell.s] : {};
      const styleKey = `search_${index++}`;
      snapshot.styles[styleKey] = { ...(base || {}), bg: { rgb: "#FFF2CC" } };
      cell.s = styleKey;
    }
  }
}

export default function UniverExcelViewer({ fusionId, sheet, zoom, search }: { fusionId: string; sheet: string; zoom: number; search: string }) {
  const containerRef = useRef<HTMLDivElement>(null);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState("");

  useEffect(() => {
    const container = containerRef.current;
    if (!container) return;
    let disposed = false;
    let univerInstance: { dispose: () => void } | null = null;
    const containerId = `univer-${fusionId}-${sheet.replace(/[^A-Za-z0-9]/g, "-")}-${zoom}`;
    container.id = containerId;
    setLoading(true);
    setError("");

    async function initialize() {
      try {
        const snapshot = await api.snapshot(fusionId, sheet);
        if (disposed) return;
        const worksheet = snapshot.sheets[snapshot.sheetOrder[0]];
        worksheet.zoomRatio = zoom / 100;
        highlightMatches(snapshot, search);
        const { univer, univerAPI } = createUniver({
          locale: LocaleType.FR_FR,
          locales: { [LocaleType.FR_FR]: SheetsCoreFrFR },
          presets: [UniverSheetsCorePreset({ container: containerId })],
        });
        univerInstance = univer;
        univerAPI.createWorkbook(snapshot);
        if (!disposed) setLoading(false);
      } catch (exception) {
        if (!disposed) {
          setError(exception instanceof Error ? exception.message : "Impossible d’afficher la feuille.");
          setLoading(false);
        }
      }
    }
    initialize();
    return () => {
      disposed = true;
      if (univerInstance) {
        try { univerInstance.dispose(); } catch {}
      }
      container.innerHTML = "";
    };
  }, [fusionId, sheet, zoom, search]);

  return (
    <div className="relative h-[65vh] w-full bg-white">
      <div ref={containerRef} className="h-full w-full" />
      {loading && <div className="absolute inset-0 flex items-center justify-center bg-white/80 text-sm text-slate-500">Chargement de la mise en forme Excel…</div>}
      {error && <div className="absolute inset-0 flex items-center justify-center bg-white/90 p-6 text-center text-sm text-red-700">{error}</div>}
    </div>
  );
}
