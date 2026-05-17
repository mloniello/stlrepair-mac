/**
 * HTTP client for the local FastAPI mesh repair backend.
 */

import type {
  ProgressResponse,
  RepairPreset,
  RepairReport,
  RepairStrength,
  UploadResponse,
} from "../types";

// Empty VITE_API_URL = same origin (bundled desktop EXE).
const API_BASE = (import.meta.env.VITE_API_URL ?? "").replace(/\/$/, "");

async function request<T>(path: string, init?: RequestInit): Promise<T> {
  const res = await fetch(`${API_BASE}${path}`, init);
  if (!res.ok) {
    const body = await res.json().catch(() => ({}));
    throw new Error((body as { detail?: string }).detail || res.statusText || "Request failed");
  }
  return res.json() as Promise<T>;
}

export function meshUrl(meshId: string): string {
  return `${API_BASE}/api/mesh/${meshId}`;
}

export async function checkHealth(): Promise<boolean> {
  try {
    await request<{ status: string }>("/api/health");
    return true;
  } catch {
    return false;
  }
}

export async function uploadStl(file: File, onProgress?: (pct: number) => void): Promise<UploadResponse> {
  const form = new FormData();
  form.append("file", file);

  return new Promise((resolve, reject) => {
    const xhr = new XMLHttpRequest();
    xhr.open("POST", `${API_BASE}/api/upload`);
    xhr.upload.onprogress = (e) => {
      if (e.lengthComputable && onProgress) {
        onProgress(e.loaded / e.total);
      }
    };
    xhr.onload = () => {
      try {
        const data = JSON.parse(xhr.responseText);
        if (xhr.status >= 200 && xhr.status < 300) {
          resolve(data as UploadResponse);
        } else {
          reject(new Error(data.detail || "Upload failed"));
        }
      } catch {
        reject(new Error("Invalid server response"));
      }
    };
    xhr.onerror = () => reject(new Error("Network error during upload"));
    xhr.send(form);
  });
}

export async function startRepair(
  fileId: string,
  strength: RepairStrength
): Promise<{ job_id: string; repaired_id: string }> {
  return request("/api/repair", {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify({ file_id: fileId, strength }),
  });
}

export async function pollRepairProgress(jobId: string): Promise<ProgressResponse> {
  return request(`/api/repair/${jobId}/progress`);
}

export async function exportStl(repairedId: string): Promise<Blob> {
  const res = await fetch(`${API_BASE}/api/export/${repairedId}`);
  if (!res.ok) throw new Error("Export failed");
  return res.blob();
}

export async function downloadReportJson(jobId: string): Promise<RepairReport> {
  return request(`/api/report/${jobId}`);
}

export async function listPresets(): Promise<RepairPreset[]> {
  return request("/api/presets");
}

export async function savePreset(preset: RepairPreset): Promise<RepairPreset> {
  return request("/api/presets", {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify(preset),
  });
}

export async function deletePreset(presetId: string): Promise<void> {
  await request(`/api/presets/${presetId}`, { method: "DELETE" });
}

export async function startBatchRepair(
  fileIds: string[],
  strength: RepairStrength
): Promise<{ job_id: string }> {
  return request("/api/batch/repair", {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify({ file_ids: fileIds, strength }),
  });
}

export async function getBatchResults(jobId: string): Promise<RepairReport[]> {
  return request(`/api/batch/${jobId}/results`);
}
