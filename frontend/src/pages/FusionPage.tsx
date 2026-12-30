import { useEffect, useState } from "react";
import { Eye, FlaskConical, FileSpreadsheet, ShieldCheck } from "lucide-react";
import { api } from "../services/api";
import type { FileMetadata, Fusion, ValidationResult } from "../types";
import ExcelViewer from "../components/ExcelViewer";

export default function FusionPage({
  files,
  fileIds,
  validation,
  targetYear,
  onTargetYearChange,
  trimestre,
  onTrimestreChange,
  onGenerated,
}: {
  files: FileMetadata[];
  fileIds: string[];
  validation: ValidationResult | null;
  targetYear: string;
  onTargetYearChange: (year: string) => void;
  trimestre: number;
  onTrimestreChange: (trimestre: number) => void;
  onGenerated: (fusion: Fusion) => void;
}) {
  const templates = files.filter((file) => file.role === "template");
  const yearOptions = Array.from(new Set([...(validation?.detected_years || []), ...(targetYear ? [targetYear] : [])]));
  const [templateId, setTemplateId] = useState("");
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState("");
  const [previewFusion, setPreviewFusion] = useState<Fusion | null>(null);

  useEffect(() => {
    if (!templateId && templates.length) setTemplateId(templates[0].id);
  }, [files]);

  useEffect(() => {
    setPreviewFusion(null);
  }, [templateId, targetYear, trimestre]);

  async function generate(preview = false) {
    setLoading(true);
    setError("");
    try {
      const resolutions = Object.fromEntries((validation?.anomalies || []).filter((item) => item.resolved).map((item) => [item.id, true]));
      const fusion = await api.generate({
        file_ids: fileIds,
        template_file_id: templateId || undefined,
        target_year: targetYear || undefined,
        trimestre,
        resolutions,
        preview,
      });
      if (preview) setPreviewFusion(fusion);
      else onGenerated(fusion);
    } catch (exception) {
      setError(exception instanceof Error ? exception.message : "Échec de la fusion.");
    } finally {
      setLoading(false);
    }
  }

  return (
    <div className="mx-auto max-w-7xl space-y-6">
      <div className="cio-card p-6">
        <div className="flex items-center gap-3">
          <div className="rounded-xl bg-emerald-50 p-3 text-cio-green"><FlaskConical size={26} /></div>
          <div>
            <h2 className="text-lg font-bold text-cio-dark">Lancer la consolidation statistique</h2>
            <p className="text-sm text-slate-500">Les effectifs sont additionnés et les pourcentages sont recalculés.</p>
          </div>
        </div>
      </div>
      <div className="cio-card space-y-5 p-6">
        <div>
          <label className="mb-2 block text-sm font-semibold text-slate-700">Classeur modèle CIO</label>
          <select className="cio-input" value={templateId} onChange={(event) => setTemplateId(event.target.value)}>
            <option value="">Sélectionner un modèle</option>
            {templates.map((file) => <option key={file.id} value={file.id}>{file.filename}</option>)}
          </select>
          <p className="mt-2 flex items-center gap-2 text-xs text-slate-500"><FileSpreadsheet size={15} /> Les anciennes données du modèle sont effacées, ses styles et ses feuilles sont conservés.</p>
        </div>
        <div className="grid gap-4 sm:grid-cols-2">
          <div>
            <label className="mb-2 block text-sm font-semibold text-slate-700">Année scolaire forcée</label>
            <input className="cio-input" list="school-years" value={targetYear} onChange={(event) => onTargetYearChange(event.target.value)} placeholder="2026-2027" />
            <datalist id="school-years">{yearOptions.map((year) => <option key={year} value={year} />)}</datalist>
          </div>
          <div>
            <label className="mb-2 block text-sm font-semibold text-slate-700">Trimestre</label>
            <select className="cio-input" value={trimestre} onChange={(event) => onTrimestreChange(Number(event.target.value))}>
              {[1, 2, 3, 4].map((value) => <option key={value} value={value}>{value}er trimestre</option>)}
            </select>
          </div>
        </div>
        <div className="rounded-xl bg-slate-50 p-4 text-sm text-slate-600">
          <div className="font-semibold text-cio-dark">{fileIds.length} fichier(s) source(s) sélectionné(s)</div>
          <div className="mt-1">L’année choisie est appliquée à tous les fichiers importés, sans exclusion.</div>
        </div>
        {error && <p className="rounded-xl bg-red-50 p-3 text-sm text-red-700">{error}</p>}
        <div className="flex flex-wrap gap-3">
          <button className="cio-button-secondary" onClick={() => generate(true)} disabled={loading || !fileIds.length || !templateId || !targetYear}>
            <Eye size={18} /> {loading ? "Traitement…" : "Aperçu du classeur"}
          </button>
          <button className="cio-button-primary flex-1 py-3" onClick={() => generate(false)} disabled={loading || !fileIds.length || !templateId || !targetYear}>
            <FlaskConical size={18} /> {loading ? "Génération en cours…" : "GÉNÉRER LE CLASSEUR FUSIONNÉ"}
          </button>
        </div>
      </div>
      {validation && (
        <div className={`flex items-center gap-3 rounded-xl p-4 text-sm ${validation.can_fuse ? "bg-emerald-50 text-cio-green" : "bg-amber-50 text-amber-800"}`}>
          <ShieldCheck size={20} />
          {validation.can_fuse ? "Validation terminée : vous pouvez générer le classeur." : "Des anomalies restent bloquantes. Retournez à la page Validation pour les examiner."}
        </div>
      )}
      {previewFusion && (
        <div className="space-y-3">
          <div className="rounded-xl border border-blue-200 bg-blue-50 p-4 text-sm text-cio-blue">
            Aperçu avant génération définitive. Vérifiez l’alignement et la mise en forme, puis cliquez sur <strong>GÉNÉRER LE CLASSEUR FUSIONNÉ</strong> si tout est correct.
          </div>
          <ExcelViewer fusionId={previewFusion.id} />
        </div>
      )}
    </div>
  );
}
