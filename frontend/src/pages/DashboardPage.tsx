import { useEffect, useState } from "react";
import { AlertTriangle, FileCheck2, Files, School } from "lucide-react";
import { Bar, BarChart, CartesianGrid, Cell, Line, LineChart, Pie, PieChart, ResponsiveContainer, Tooltip, XAxis, YAxis } from "recharts";
import { api } from "../services/api";
import type { DashboardData } from "../types";

const COLORS = ["#123B5D", "#1F7A5A"];

export default function DashboardPage({ refreshKey }: { refreshKey: number }) {
  const [data, setData] = useState<DashboardData | null>(null);
  const [error, setError] = useState("");
  useEffect(() => {
    api.dashboard().then(setData).catch((exception) => setError(exception.message));
  }, [refreshKey]);
  if (error) return <p className="rounded-xl bg-red-50 p-4 text-red-700">{error}</p>;
  if (!data) return <p className="text-sm text-slate-500">Chargement du tableau de bord…</p>;
  const stats = data.statistics;
  const overall = stats.overall || {};
  const cards = [
    { label: "Établissements importés", value: data.establishments, icon: School, color: "bg-blue-50 text-cio-blue" },
    { label: "Fichiers analysés", value: data.files_analyzed, icon: FileCheck2, color: "bg-emerald-50 text-cio-green" },
    { label: "Anomalies bloquantes", value: data.anomalies.blocking, icon: AlertTriangle, color: "bg-amber-50 text-amber-700" },
    { label: "Année scolaire cible", value: data.school_years.at(-1) || "À définir", icon: Files, color: "bg-slate-100 text-slate-700" },
  ];
  const cycleData = [
    { name: "1er cycle", value: stats.cycle1?.enrolled_total || 0 },
    { name: "2nd cycle", value: stats.cycle2?.enrolled_total || 0 },
  ];
  const genderData = [
    { name: "Filles", value: overall.enrolled_girls || 0 },
    { name: "Garçons", value: overall.enrolled_boys || 0 },
  ];
  const levelData = (data.level_comparison || []).map((item) => ({ ...item, pass_rate: item.pass_rate == null ? null : Number((item.pass_rate * 100).toFixed(1)) }));
  return (
    <div className="space-y-6">
      <div className="grid gap-4 sm:grid-cols-2 xl:grid-cols-4">
        {cards.map((card) => {
          const Icon = card.icon;
          return (
            <div key={card.label} className="cio-card p-5">
              <div className={`mb-4 inline-flex rounded-xl p-2.5 ${card.color}`}><Icon size={22} /></div>
              <div className="text-2xl font-black text-cio-dark">{card.value}</div>
              <div className="mt-1 text-sm text-slate-500">{card.label}</div>
            </div>
          );
        })}
      </div>
      <div className="grid gap-6 xl:grid-cols-2">
        <div className="cio-card p-5">
          <h2 className="font-bold text-cio-dark">Répartition des établissements</h2>
          <p className="text-xs text-slate-500">Public et privé détectés dans les fichiers</p>
          <div className="mt-4 h-64">
            <ResponsiveContainer width="100%" height="100%">
              <PieChart>
                <Pie data={data.status_distribution || []} dataKey="value" nameKey="name" innerRadius={55} outerRadius={85} paddingAngle={4}>
                  {(data.status_distribution || []).map((_, index) => <Cell key={index} fill={COLORS[index % COLORS.length]} />)}
                </Pie>
                <Tooltip />
              </PieChart>
            </ResponsiveContainer>
          </div>
        </div>
        <div className="cio-card p-5">
          <h2 className="font-bold text-cio-dark">Effectifs inscrits par cycle</h2>
          <p className="text-xs text-slate-500">Sommes des effectifs, pas de moyenne des pourcentages</p>
          <div className="mt-4 h-64">
            <ResponsiveContainer width="100%" height="100%">
              <BarChart data={cycleData}>
                <CartesianGrid strokeDasharray="3 3" vertical={false} />
                <XAxis dataKey="name" /><YAxis /><Tooltip />
                <Bar dataKey="value" fill="#1F7A5A" radius={[8, 8, 0, 0]} />
              </BarChart>
            </ResponsiveContainer>
          </div>
        </div>
        <div className="cio-card p-5">
          <h2 className="font-bold text-cio-dark">Répartition filles / garçons</h2>
          <div className="mt-4 h-64">
            <ResponsiveContainer width="100%" height="100%">
              <BarChart data={genderData}>
                <CartesianGrid strokeDasharray="3 3" vertical={false} />
                <XAxis dataKey="name" /><YAxis /><Tooltip />
                <Bar dataKey="value" fill="#123B5D" radius={[8, 8, 0, 0]} />
              </BarChart>
            </ResponsiveContainer>
          </div>
        </div>
        <div className="cio-card p-5">
          <h2 className="font-bold text-cio-dark">Taux d’obtention de la moyenne par niveau</h2>
          <div className="mt-4 h-64">
            <ResponsiveContainer width="100%" height="100%">
              <LineChart data={levelData}>
                <CartesianGrid strokeDasharray="3 3" vertical={false} />
                <XAxis dataKey="level" /><YAxis unit="%" /><Tooltip />
                <Line type="monotone" dataKey="pass_rate" stroke="#1F7A5A" strokeWidth={3} dot={{ r: 4 }} />
              </LineChart>
            </ResponsiveContainer>
          </div>
        </div>
      </div>
      {data.last_fusion && (
        <div className="cio-card flex flex-wrap items-center justify-between gap-3 border-l-4 border-l-cio-green p-5">
          <div>
            <h2 className="font-bold text-cio-dark">Dernière fusion générée</h2>
            <p className="mt-1 text-sm text-slate-500">{data.last_fusion.filename}</p>
          </div>
          <span className="rounded-full bg-emerald-50 px-3 py-1 text-xs font-semibold text-cio-green">Classeur disponible</span>
        </div>
      )}
    </div>
  );
}
