import { useRef, useState } from "react";
import { CheckCircle2, FileSpreadsheet, Trash2, UploadCloud } from "lucide-react";
import { api } from "../services/api";
import type { FileMetadata } from "../types";

function formatSize(size: number): string {
  if (size < 1024) return `${size} o`;
  if (size < 1024 * 1024) return `${(size / 1024).toFixed(1)} Ko`;
  return `${(size / (1024 * 1024)).toFixed(1)} Mo`;
}

export default function FileUploader({
  role,
  files,
  title,
  description,
  onUploaded,
  onDeleted,
}: {
  role: "source" | "template";
  files: FileMetadata[];
  title: string;
  description: string;
  onUploaded: (files: FileMetadata[]) => void;
  onDeleted: (id: string) => void;
}) {
  const input = useRef<HTMLInputElement>(null);
  const [dragging, setDragging] = useState(false);
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState("");

  async function upload(selected: FileList | File[]) {
    if (!selected.length) return;
    setLoading(true);
    setError("");
    try {
      const uploaded = await api.uploadFiles(selected, role);
      onUploaded(uploaded);
    } catch (exception) {
      setError(exception instanceof Error ? exception.message : "Échec de l’importation.");
    } finally {
      setLoading(false);
      if (input.current) input.current.value = "";
    }
  }

  return (
    <section className="cio-card p-5">
      <div className="mb-4">
        <h2 className="text-base font-bold text-cio-dark">{title}</h2>
        <p className="mt-1 text-sm text-slate-500">{description}</p>
      </div>
      <div
        onDragOver={(event) => { event.preventDefault(); setDragging(true); }}
        onDragLeave={() => setDragging(false)}
        onDrop={(event) => { event.preventDefault(); setDragging(false); upload(event.dataTransfer.files); }}
        onClick={() => input.current?.click()}
        className={`cursor-pointer rounded-2xl border-2 border-dashed p-6 text-center transition ${dragging ? "border-cio-green bg-emerald-50" : "border-slate-300 bg-slate-50 hover:border-cio-green"}`}
      >
        <input ref={input} type="file" accept=".xlsx" multiple={role === "source"} className="hidden" onChange={(event) => event.target.files && upload(event.target.files)} />
        <UploadCloud className="mx-auto text-cio-green" size={30} />
        <p className="mt-3 text-sm font-semibold text-cio-dark">{loading ? "Importation en cours…" : "Glissez vos fichiers Excel ici"}</p>
        <p className="mt-1 text-xs text-slate-500">ou cliquez pour sélectionner · .xlsx · 20 Mo maximum</p>
      </div>
      {error && <p className="mt-3 rounded-xl bg-red-50 p-3 text-sm text-red-700">{error}</p>}
      <div className="mt-4 space-y-2">
        {files.map((file) => (
          <div key={file.id} className="flex items-center gap-3 rounded-xl border border-slate-200 p-3">
            <FileSpreadsheet className="shrink-0 text-cio-green" size={22} />
            <div className="min-w-0 flex-1">
              <div className="truncate text-sm font-semibold text-slate-800">{file.filename}</div>
              <div className="mt-0.5 truncate text-xs text-slate-500">
                {formatSize(file.size)} · {file.analysis?.establishment.name || (file.role === "template" ? "Classeur modèle" : "Analyse disponible après import")}
              </div>
            </div>
            {file.status === "duplicate" ? (
              <span className="rounded-full bg-amber-50 px-2 py-1 text-xs font-semibold text-amber-700">Doublon</span>
            ) : file.analysis ? (
              <CheckCircle2 className="shrink-0 text-cio-green" size={18} />
            ) : null}
            <button className="rounded-lg p-2 text-slate-400 hover:bg-red-50 hover:text-red-600" onClick={async () => { await api.deleteFile(file.id); onDeleted(file.id); }} aria-label="Supprimer">
              <Trash2 size={17} />
            </button>
          </div>
        ))}
        {!files.length && <p className="py-3 text-center text-sm text-slate-400">Aucun fichier importé.</p>}
      </div>
    </section>
  );
}
