/**
 * Repair pipeline log output with status coloring.
 */

import type { RepairLogEntry } from "../types";

interface RepairLogPanelProps {
  log: RepairLogEntry[];
}

export default function RepairLogPanel({ log }: RepairLogPanelProps) {
  if (!log.length) {
    return (
      <section className="panel-section">
        <h3>Repair log</h3>
        <p style={{ margin: 0, color: "var(--text-secondary)", fontSize: "0.85rem" }}>
          Run repair to see step-by-step output
        </p>
      </section>
    );
  }

  return (
    <section className="panel-section">
      <h3>Repair log</h3>
      <div className="repair-log">
        {log.map((entry, i) => (
          <div key={i} className={`log-entry ${entry.status}`}>
            <strong>{entry.step}</strong> [{entry.status}] — {entry.message}
            {entry.duration_ms > 0 && (
              <span style={{ color: "var(--text-secondary)" }}> ({entry.duration_ms} ms)</span>
            )}
          </div>
        ))}
      </div>
    </section>
  );
}
