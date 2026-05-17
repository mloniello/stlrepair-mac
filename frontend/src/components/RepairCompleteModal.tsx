/**
 * Modal shown after a successful mesh repair with before/after statistics.
 */

import type { RepairReport } from "../types";

interface RepairCompleteModalProps {
  report: RepairReport;
  filename?: string;
  onExport: () => void;
  onClose: () => void;
  exportBusy?: boolean;
}

function StatRow({ label, before, after }: { label: string; before: string; after: string }) {
  return (
    <div className="repair-modal-stat-row">
      <span className="repair-modal-stat-label">{label}</span>
      <span className="repair-modal-stat-before">{before}</span>
      <span className="repair-modal-stat-arrow">→</span>
      <span className="repair-modal-stat-after">{after}</span>
    </div>
  );
}

export default function RepairCompleteModal({
  report,
  filename,
  onExport,
  onClose,
  exportBusy,
}: RepairCompleteModalProps) {
  const orig = report.original_stats;
  const rep = report.repaired_stats;

  const fmt = (n: number) => n.toLocaleString();
  const yesNo = (v: boolean) => (v ? "Yes" : "No");

  return (
    <div className="modal-overlay" role="dialog" aria-modal="true" aria-labelledby="repair-modal-title">
      <div className="modal-card">
        <h2 id="repair-modal-title">Repair complete</h2>
        {filename && <p className="repair-modal-filename">{filename}</p>}

        <div className="repair-modal-stats">
          <StatRow label="Vertices" before={fmt(orig.vertex_count)} after={fmt(rep.vertex_count)} />
          <StatRow label="Faces" before={fmt(orig.face_count)} after={fmt(rep.face_count)} />
          <StatRow label="Watertight" before={yesNo(orig.watertight)} after={yesNo(rep.watertight)} />
          <StatRow
            label="Non-manifold edges"
            before={orig.non_manifold_edges < 0 ? "—" : fmt(orig.non_manifold_edges)}
            after={rep.non_manifold_edges < 0 ? "—" : fmt(rep.non_manifold_edges)}
          />
        </div>

        <p className="repair-modal-hint">Preview updated to side-by-side comparison.</p>

        <div className="modal-actions">
          <button type="button" className="btn btn-primary" onClick={onExport} disabled={exportBusy}>
            {exportBusy ? "Exporting…" : "Export repaired STL"}
          </button>
          <button type="button" className="btn" onClick={onClose}>
            Okay
          </button>
        </div>
      </div>
    </div>
  );
}

