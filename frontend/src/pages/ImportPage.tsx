import { useState } from "react";
import { CheckCircle2, FileSpreadsheet, Sparkles } from "lucide-react";
import FileUploader from "../components/FileUploader";
import { api } from "../services/api";
import type { FileMetadata } from "../types";

export default function ImportPage({
  files,
  onFilesChanged,
  onAnalyzed,
}: {
  files: FileMetadata[];
  onFilesChanged: () => void;
  onAnalyzed: () => void;
}) {
  const [message, setMessage] = useState("");
  const sources = files.filter((file) => file.role === "source");
  const templates = files.filter((file) => file.role === "template");

  async function sourceUploaded(uploaded: FileMetadata[]) {
    onFilesChanged();
    if (!uploaded.length) return;
    const sourceFiles = uploaded.filter((file) => file.role === "source");
    const referenceFiles = uploaded.filter((file) => file.role === "template");
    if (!sourceFiles.length) {
      setMessage("Classeur de fusion reconnu et placé dans Classeur de référence.");
      onAnalyzed();
      return;
    }
    setMessage("Analyse automatique des structures et des données…");
    try {
      await api.analyze(sourceFiles.map((file) => file.id));
      const referenceMessage = referenceFiles.length ? " Le classeur FUSION a été classé comme référence." : "";
      setMessage(`${sourceFiles.length} fichier(s) analysé(s) avec succès.${referenceMessage}`);
      onAnalyzed();
    } catch (exception) {
      setMessage(exception instanceof Error ? exception.message : "Échec de l’analyse.");
    }
  }

  return (
    <div className="space-y-6">
      <div className="grid gap-4 md:grid-cols-3">
        {["Importer les fichiers", "Analyser les structures", "Valider puis fusionner"].map((step, index) => (
          <div key={step} className="cio-card flex items-center gap-3 p-4">
            <span className="flex h-8 w-8 items-center justify-center rounded-full bg-cio-blue text-sm font-bold text-white">{index + 1}</span>
            <span className="text-sm font-semibold text-slate-700">{step}</span>
          </div>
        ))}
      </div>
      {message && <div className="flex items-center gap-2 rounded-xl bg-emerald-50 p-3 text-sm text-cio-green"><CheckCircle2 size={18} />{message}</div>}
      <div className="grid gap-6 xl:grid-cols-2">
        <FileUploader
          role="source"
          files={sources}
          title="Importation des établissements"
          description="Sélectionnez plusieurs fichiers .xlsx des établissements. L’analyse démarre automatiquement."
          onUploaded={sourceUploaded}
          onDeleted={() => onFilesChanged()}
        />
        <FileUploader
          role="template"
          files={templates}
          title="Classeur de référence"
          description="Importez le classeur de fusion CIO qui servira de modèle de sortie. Ses anciennes données seront remplacées."
          onUploaded={() => onFilesChanged()}
          onDeleted={() => onFilesChanged()}
        />
      </div>
      <div className="cio-card p-5">
        <div className="flex items-center gap-2"><Sparkles className="text-cio-green" size={20} /><h2 className="font-bold text-cio-dark">Contrôles automatiques</h2></div>
        <div className="mt-4 grid gap-3 text-sm text-slate-600 sm:grid-cols-2">
          <span className="flex items-center gap-2"><FileSpreadsheet size={17} /> Détection des feuilles et colonnes</span>
          <span className="flex items-center gap-2"><FileSpreadsheet size={17} /> Contrôle des années et trimestres</span>
          <span className="flex items-center gap-2"><FileSpreadsheet size={17} /> Détection des doublons et cellules vides</span>
          <span className="flex items-center gap-2"><FileSpreadsheet size={17} /> Vérification des totaux et pourcentages</span>
        </div>
      </div>
    </div>
  );
}
