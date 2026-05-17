/**
 * Displays mesh statistics (vertices, faces, watertight, etc.).
 */

import type { MeshStats } from "../types";

interface StatsPanelProps {
  title: string;
  stats: MeshStats | null;
}

function formatBytes(n: number): string {
  if (n < 1024) return `${n} B`;
  if (n < 1024 * 1024) return `${(n / 1024).toFixed(1)} KB`;
  return `${(n / (1024 * 1024)).toFixed(2)} MB`;
}

export default function StatsPanel({ title, stats }: StatsPanelProps) {
  if (!stats) {
    return (
      <section className="panel-section">
        <h3>{title}</h3>
        <p style={{ margin: 0, color: "var(--text-secondary)", fontSize: "0.85rem" }}>
          No data
        </p>
      </section>
    );
  }

  const [dx, dy, dz] = stats.bounding_dimensions;

  return (
    <section className="panel-section">
      <h3>{title}</h3>
      <div className="stats-grid">
        <div className="stat-item">
          <span className="stat-label">Vertices</span>
          <span className="stat-value">{stats.vertex_count.toLocaleString()}</span>
        </div>
        <div className="stat-item">
          <span className="stat-label">Faces</span>
          <span className="stat-value">{stats.face_count.toLocaleString()}</span>
        </div>
        <div className="stat-item">
          <span className="stat-label">Watertight</span>
          <span className={`stat-value ${stats.watertight ? "ok" : "warn"}`}>
            {stats.watertight ? "Yes" : "No"}
          </span>
        </div>
        <div className="stat-item">
          <span className="stat-label">Non-manifold edges</span>
          <span
            className={`stat-value ${
              stats.non_manifold_edges === 0 ? "ok" : stats.non_manifold_edges > 0 ? "warn" : ""
            }`}
          >
            {stats.non_manifold_edges < 0 ? "—" : stats.non_manifold_edges}
          </span>
        </div>
        <div className="stat-item" style={{ gridColumn: "1 / -1" }}>
          <span className="stat-label">Bounding box (X × Y × Z)</span>
          <span className="stat-value">
            {dx.toFixed(2)} × {dy.toFixed(2)} × {dz.toFixed(2)}
          </span>
        </div>
        {stats.volume != null && (
          <div className="stat-item">
            <span className="stat-label">Volume</span>
            <span className="stat-value">{stats.volume.toFixed(4)}</span>
          </div>
        )}
        <div className="stat-item">
          <span className="stat-label">File size</span>
          <span className="stat-value">{formatBytes(stats.file_size_bytes)}</span>
        </div>
      </div>
    </section>
  );
}
