import { useEffect, useState } from "react";
import { Save, Settings } from "lucide-react";

export default function SettingsPage({
  year,
  trimestre,
  onSave,
}: {
  year: string;
  trimestre: number;
  onSave: (year: string, trimestre: number) => void;
}) {
  const [draftYear, setDraftYear] = useState(year);
  const [draftTrimestre, setDraftTrimestre] = useState(trimestre);
  const [saved, setSaved] = useState(false);

  useEffect(() => {
    setDraftYear(year);
    setDraftTrimestre(trimestre);
  }, [year, trimestre]);

  function save() {
    onSave(draftYear, draftTrimestre);
    setSaved(true);
  }

  return (
    <div className="mx-auto max-w-2xl space-y-6">
      <div className="cio-card p-6">
        <div className="flex items-center gap-3"><Settings className="text-cio-green" /><h2 className="text-lg font-bold text-cio-dark">Paramètres par défaut</h2></div>
        <p className="mt-2 text-sm text-slate-500">Ces valeurs seront proposées pour les prochains trimestres et les prochaines années scolaires.</p>
        <div className="mt-6 grid gap-4 sm:grid-cols-2">
          <div><label className="mb-2 block text-sm font-semibold">Année scolaire</label><input className="cio-input" value={draftYear} onChange={(event) => setDraftYear(event.target.value)} placeholder="2026-2027" /></div>
          <div><label className="mb-2 block text-sm font-semibold">Trimestre</label><select className="cio-input" value={draftTrimestre} onChange={(event) => setDraftTrimestre(Number(event.target.value))}>{[1, 2, 3, 4].map((value) => <option key={value} value={value}>{value}er trimestre</option>)}</select></div>
        </div>
        <button className="cio-button-primary mt-5" onClick={save}><Save size={17} /> Enregistrer</button>
        {saved && <p className="mt-3 text-sm text-cio-green">Préférences enregistrées dans ce navigateur.</p>}
      </div>
      <div className="cio-card p-6">
        <h2 className="font-bold text-cio-dark">Assistant Gemini</h2>
        <p className="mt-2 text-sm text-slate-600">Pour activer l’assistance IA, configurez la variable d’environnement backend <code className="rounded bg-slate-100 px-1.5 py-0.5">GEMINI_API_KEY</code>. Sans clé, l’application utilise ses règles métier de validation.</p>
        <p className="mt-3 text-xs text-slate-500">La clé ne doit jamais être commitée dans le dépôt ni exposée dans le frontend.</p>
      </div>
    </div>
  );
}
