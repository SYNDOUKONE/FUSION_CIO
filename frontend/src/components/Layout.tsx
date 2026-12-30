import { useState, type ReactNode } from "react";
import {
  BarChart3,
  FileClock,
  Files,
  FlaskConical,
  LayoutDashboard,
  Menu,
  Settings,
  Sheet,
  Sparkles,
  Upload,
  X,
} from "lucide-react";

const navigation = [
  { id: "dashboard", label: "Tableau de bord", icon: LayoutDashboard },
  { id: "import", label: "Importation", icon: Upload },
  { id: "analysis", label: "Analyse", icon: Files },
  { id: "validation", label: "Validation", icon: Sparkles },
  { id: "fusion", label: "Fusion", icon: FlaskConical },
  { id: "results", label: "Résultats", icon: Sheet },
  { id: "history", label: "Historique", icon: FileClock },
  { id: "settings", label: "Paramètres", icon: Settings },
];

export default function Layout({
  page,
  onNavigate,
  children,
}: {
  page: string;
  onNavigate: (page: string) => void;
  children: ReactNode;
}) {
  const [open, setOpen] = useState(false);
  const current = navigation.find((item) => item.id === page) || navigation[0];
  return (
    <div className="min-h-screen bg-cio-light">
      {open && <button className="fixed inset-0 z-30 bg-slate-900/40 lg:hidden" onClick={() => setOpen(false)} aria-label="Fermer" />}
      <aside className={`fixed inset-y-0 left-0 z-40 flex w-64 flex-col bg-cio-dark text-white transition-transform lg:translate-x-0 ${open ? "translate-x-0" : "-translate-x-full"}`}>
        <div className="flex items-center justify-between px-6 py-6">
          <div>
            <div className="text-xl font-black tracking-tight">CIO FUSION</div>
            <div className="mt-1 text-xs text-emerald-300">YAMOUSSOUKRO · STATISTIQUES SCOLAIRES</div>
          </div>
          <button className="lg:hidden" onClick={() => setOpen(false)}><X size={20} /></button>
        </div>
        <nav className="mt-2 flex-1 space-y-1 px-3">
          {navigation.map((item) => {
            const Icon = item.icon;
            return (
              <button
                key={item.id}
                onClick={() => { onNavigate(item.id); setOpen(false); }}
                className={`flex w-full items-center gap-3 rounded-xl px-3 py-2.5 text-left text-sm transition ${page === item.id ? "bg-cio-green text-white" : "text-slate-300 hover:bg-white/10 hover:text-white"}`}
              >
                <Icon size={18} />
                {item.label}
              </button>
            );
          })}
        </nav>
        <div className="m-4 rounded-xl bg-white/5 p-4 text-xs text-slate-300">
          <BarChart3 className="mb-2 text-emerald-300" size={20} />
          Consolidation fiable, contrôlable et réutilisable.
        </div>
      </aside>
      <div className="lg:pl-64">
        <header className="sticky top-0 z-20 flex items-center justify-between border-b border-slate-200 bg-white/90 px-4 py-4 backdrop-blur md:px-8">
          <div className="flex items-center gap-3">
            <button className="rounded-lg border p-2 lg:hidden" onClick={() => setOpen(true)}><Menu size={20} /></button>
            <div>
              <h1 className="text-lg font-bold text-cio-dark">{current.label}</h1>
              <p className="text-xs text-slate-500">CIO YAMOUSSOUKRO · DRENA</p>
            </div>
          </div>
          <div className="hidden items-center gap-2 rounded-full bg-emerald-50 px-3 py-1.5 text-xs font-semibold text-cio-green sm:flex">
            <span className="h-2 w-2 rounded-full bg-cio-green" /> Application opérationnelle
          </div>
        </header>
        <main className="p-4 md:p-8">{children}</main>
      </div>
    </div>
  );
}
