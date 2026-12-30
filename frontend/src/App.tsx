import { useCallback, useEffect, useState } from "react";
import Layout from "./components/Layout";
import { api } from "./services/api";
import type { Analysis, FileMetadata, Fusion, ValidationResult } from "./types";
import DashboardPage from "./pages/DashboardPage";
import ImportPage from "./pages/ImportPage";
import AnalysisPage from "./pages/AnalysisPage";
import ValidationPage from "./pages/ValidationPage";
import FusionPage from "./pages/FusionPage";
import ResultsPage from "./pages/ResultsPage";
import HistoryPage from "./pages/HistoryPage";
import SettingsPage from "./pages/SettingsPage";

export default function App() {
  const [page, setPage] = useState("dashboard");
  const [files, setFiles] = useState<FileMetadata[]>([]);
  const [analyses, setAnalyses] = useState<Analysis[]>([]);
  const [validation, setValidation] = useState<ValidationResult | null>(null);
  const [targetYear, setTargetYear] = useState(() => localStorage.getItem("cio_default_year") || "");
  const [trimestre, setTrimestre] = useState(() => Number(localStorage.getItem("cio_default_trimestre") || 1));
  const [fusion, setFusion] = useState<Fusion | null>(null);
  const [refreshKey, setRefreshKey] = useState(0);
  const [error, setError] = useState("");

  const refresh = useCallback(async (resetValidation = false) => {
    try {
      const [nextFiles, nextAnalysis] = await Promise.all([api.listFiles(), api.listAnalysis()]);
      setFiles(nextFiles);
      setAnalyses(nextAnalysis);
      if (resetValidation) setValidation(null);
      setRefreshKey((value) => value + 1);
    } catch (exception) {
      setError(exception instanceof Error ? exception.message : "Erreur de connexion à l’API.");
    }
  }, []);

  useEffect(() => { refresh(); }, [refresh]);
  useEffect(() => {
    if (!targetYear && validation?.detected_years.length) {
      const year = validation.detected_years.at(-1) || "";
      setTargetYear(year);
      if (year) localStorage.setItem("cio_default_year", year);
    }
  }, [targetYear, validation]);
  const sourceIds = files.filter((file) => file.role === "source").map((file) => file.id);

  function changeTargetYear(year: string) {
    setTargetYear(year);
    if (year) localStorage.setItem("cio_default_year", year);
    setValidation(null);
  }

  function changeTrimestre(value: number) {
    setTrimestre(value);
    localStorage.setItem("cio_default_trimestre", String(value));
  }

  function saveSettings(year: string, value: number) {
    changeTargetYear(year);
    changeTrimestre(value);
  }

  function generated(result: Fusion) {
    setFusion(result);
    setPage("results");
    setRefreshKey((value) => value + 1);
  }

  return (
    <Layout page={page} onNavigate={setPage}>
      {error && <p className="mb-4 rounded-xl bg-red-50 p-3 text-sm text-red-700">{error}</p>}
      {page === "dashboard" && <DashboardPage refreshKey={refreshKey} />}
      {page === "import" && <ImportPage files={files} onFilesChanged={() => refresh(true)} onAnalyzed={() => refresh()} />}
      {page === "analysis" && <AnalysisPage analyses={analyses} fileIds={sourceIds} onAnalyzed={() => refresh(true)} />}
      {page === "validation" && <ValidationPage fileIds={sourceIds} validation={validation} targetYear={targetYear} onTargetYearChange={changeTargetYear} onValidation={setValidation} onFilesChanged={() => refresh(true)} />}
      {page === "fusion" && <FusionPage files={files} fileIds={sourceIds} validation={validation} targetYear={targetYear} onTargetYearChange={changeTargetYear} trimestre={trimestre} onTrimestreChange={changeTrimestre} onGenerated={generated} />}
      {page === "results" && <ResultsPage fusion={fusion} />}
      {page === "history" && <HistoryPage onSelect={(result) => { setFusion(result); setPage("results"); }} />}
      {page === "settings" && <SettingsPage year={targetYear} trimestre={trimestre} onSave={saveSettings} />}
    </Layout>
  );
}
