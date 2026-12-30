export interface FileMetadata {
  id: string;
  filename: string;
  role: "source" | "template";
  size: number;
  sha256: string;
  path: string;
  created_at: string;
  status: string;
  analysis?: Analysis | null;
  duplicate_of?: string | null;
}

export interface Anomaly {
  id: string;
  code: string;
  severity: string;
  message: string;
  suggestion: string;
  file_id: string;
  establishment: string;
  level: string;
  discipline: string;
  field: string;
  blocking: boolean;
  resolved: boolean;
}

export interface Establishment {
  file_id: string;
  filename: string;
  drena: string;
  name: string;
  establishment_key: string;
  status: string;
  school_year: string;
  trimester: number | null;
  levels: Record<string, { source_row: number; values: Record<string, number | null> }>;
  disciplines: Array<{
    level: string;
    genre: string;
    source_row: number;
    subjects: Record<string, { ranked: number | null; below: number | null }>;
  }>;
  sheet_names: string[];
  mapped_columns: Record<string, string>;
  anomalies: Anomaly[];
}

export interface Analysis {
  file_id: string;
  filename: string;
  establishment: Establishment;
  detected: {
    school_year: string;
    trimester: number | null;
    levels: number;
    disciplines: number;
    sheet_names: string[];
  };
}

export interface ValidationResult {
  validation_id: string;
  anomalies: Anomaly[];
  summary: { total: number; blocking: number; warnings: number; resolved: number };
  can_fuse: boolean;
  detected_years: string[];
  target_year?: string;
  year_forced?: boolean;
  excluded_establishments?: string[];
  detected_trimesters: number[];
}

export interface Fusion {
  id: string;
  created_at: string;
  school_year: string;
  trimestre: number;
  file_ids: string[];
  status: string;
  output_path: string;
  filename: string;
  summary: Record<string, any>;
}

export interface SheetInfo {
  name: string;
  rows: number;
  columns: number;
}

export interface Preview {
  sheet: string;
  sheet_names: string[];
  row_offset: number;
  row_count: number;
  total_rows: number;
  column_count: number;
  rows: any[][];
  merged_ranges: string[];
}

export interface DashboardData {
  files_imported: number;
  files_analyzed: number;
  establishments: number;
  anomalies: { total: number; blocking: number; warnings: number; resolved: number };
  school_years: string[];
  statistics: Record<string, any>;
  status_distribution?: Array<{ name: string; value: number }>;
  level_comparison?: Array<{ level: string; enrolled: number | null; pass_rate: number | null }>;
  last_fusion: Fusion | null;
}
