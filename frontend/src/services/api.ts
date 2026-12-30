import type { Analysis, DashboardData, FileMetadata, Fusion, Preview, SheetInfo, ValidationResult } from "../types";

async function request<T>(path: string, options: RequestInit = {}): Promise<T> {
  const response = await fetch(path, options);
  if (!response.ok) {
    let detail: any = response.statusText;
    try {
      detail = (await response.json()).detail;
    } catch {
      detail = await response.text();
    }
    const message = typeof detail === "string" ? detail : detail?.message || JSON.stringify(detail);
    throw new Error(message);
  }
  return response.json() as Promise<T>;
}

function jsonOptions(method: string, body: unknown): RequestInit {
  return {
    method,
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify(body),
  };
}

export const api = {
  async listFiles(role?: string): Promise<FileMetadata[]> {
    return request(`/api/files${role ? `?role=${role}` : ""}`);
  },
  async uploadFiles(files: FileList | File[], role: "source" | "template" = "source"): Promise<FileMetadata[]> {
    const form = new FormData();
    Array.from(files).forEach((file) => form.append("files", file));
    form.append("role", role);
    return request("/api/files/upload", { method: "POST", body: form });
  },
  async deleteFile(id: string): Promise<void> {
    await request(`/api/files/file/${id}`, { method: "DELETE" });
  },
  async analyze(
    fileIds: string[],
    statuses: Record<string, "PUBLIC" | "PRIVÉ"> = {},
    establishmentNames: Record<string, string> = {},
  ): Promise<Analysis[]> {
    return request("/api/files/analyze", jsonOptions("POST", { file_ids: fileIds, statuses, establishment_names: establishmentNames }));
  },
  async listAnalysis(): Promise<Analysis[]> {
    return request("/api/files/analysis");
  },
  async validate(fileIds: string[], resolutions: Record<string, boolean> = {}, targetYear?: string): Promise<ValidationResult> {
    return request("/api/fusion/validate", jsonOptions("POST", { file_ids: fileIds, resolutions, target_year: targetYear || undefined }));
  },
  async assist(anomalies: ValidationResult["anomalies"]): Promise<any> {
    return request("/api/validation/assist", jsonOptions("POST", { anomalies }));
  },
  async correctStatus(fileId: string, status: "PUBLIC" | "PRIVÉ"): Promise<any> {
    return request(`/api/files/file/${fileId}/correct-status`, jsonOptions("POST", { status, confirm: true }));
  },
  async generate(payload: {
    file_ids: string[];
    template_file_id?: string;
    target_year?: string;
    trimestre?: number;
    resolutions?: Record<string, boolean>;
    preview?: boolean;
  }): Promise<Fusion> {
    return request("/api/fusion/generate", jsonOptions("POST", payload));
  },
  async dashboard(): Promise<DashboardData> {
    return request("/api/dashboard");
  },
  async history(): Promise<Fusion[]> {
    return request("/api/fusion/history");
  },
  async sheets(fusionId: string): Promise<SheetInfo[]> {
    return request(`/api/fusion/${fusionId}/sheets`);
  },
  async preview(fusionId: string, sheet: string, offset = 0, limit = 500): Promise<Preview> {
    return request(`/api/fusion/${fusionId}/preview?sheet=${encodeURIComponent(sheet)}&offset=${offset}&limit=${limit}`);
  },
  async snapshot(fusionId: string, sheet: string): Promise<any> {
    return request(`/api/fusion/${fusionId}/snapshot?sheet=${encodeURIComponent(sheet)}`);
  },
  downloadUrl(fusionId: string): string {
    return `/api/fusion/${fusionId}/download`;
  },
};
