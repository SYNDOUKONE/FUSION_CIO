import { useState } from "react";
import { Save, Settings } from "lucide-react";

export default function SettingsPage() {
  const [year, setYear] = useState(localStorage.getItem("cio_default_year") || "2026-2027");
  const [trimestre, setTrimestre] = useState(Number(localStorage.getItem("cio_default_trimestre") || 1));
  const [saved, setSaved] = useState(false);
  function save() {
    localStorage.setItem("cio_default_year", year);
    localStorage.setItem("cio_default_trimestre", String(trimestre));
    setSaved(true);
  }
  return (
    <div className="mx-auto max-w-2xl space-y-6">
      <div className="cio-card p-6">
        <div className="flex items-center gap-3"><Settings className="text-cio-green" /><h2 className="text-lg font-bold text-cio-dark">Paramètres par défaut</h2></div>
        <div className="mt-6 grid gap-4 sm:grid-cols-2">
          <div><label className="mb-2 block text-sm font-semibold">Année scolaire</label><input className="cio-input" value={year} onChange={(event) => setYear(event.target.value)} /></div>
          <div><label className="mb-2 block text-sm font-semibold">Trimestre</label><select className="cio-input" value={trimestre} onChange={(event) => setTrimestre(Number(event.target.value))}>{[1, 2, 3, 4].map((value) => <option key={value} value={value}>{value}er trimestre</option>)}</select></div>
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
