/** Shared TypeScript types matching backend Pydantic schemas. */

export type RepairStrength = "minimal" | "standard" | "aggressive";

export interface MeshStats {
  vertex_count: number;
  face_count: number;
  watertight: boolean;
  non_manifold_edges: number;
  bounding_dimensions: [number, number, number];
  volume?: number | null;
  surface_area?: number | null;
  file_size_bytes: number;
  filename: string;
}

export interface RepairLogEntry {
  step: string;
  status: string;
  message: string;
  duration_ms: number;
  details: Record<string, unknown>;
}

export interface RepairReport {
  job_id: string;
  original_stats: MeshStats;
  repaired_stats: MeshStats;
  log: RepairLogEntry[];
  strength: RepairStrength;
  original_mesh_url: string;
  repaired_mesh_url: string;
  repaired_filename: string;
}

export interface UploadResponse {
  file_id: string;
  stats: MeshStats;
  mesh_url: string;
}

export interface ProgressResponse {
  job_id: string;
  status: string;
  progress: number;
  message: string;
  report: RepairReport | null;
  error: string | null;
}

export interface RepairPreset {
  id: string;
  name: string;
  strength: RepairStrength;
  description: string;
}

export type PreviewMode = "original" | "repaired" | "side-by-side";

export interface FileEntry {
  file_id: string;
  filename: string;
  stats: MeshStats;
  mesh_url: string;
}
