/**
 * Main application shell: upload, repair, preview, export.
 */

import { useCallback, useEffect, useMemo, useRef, useState } from "react";
import DropZone from "./components/DropZone";
import MeshViewer from "./components/MeshViewer";
import RepairCompleteModal from "./components/RepairCompleteModal";
import RepairLogPanel from "./components/RepairLogPanel";
import StatsPanel from "./components/StatsPanel";
import { useRepairJob } from "./hooks/useRepairJob";
import {
  checkHealth,
  exportStl,
  listPresets,
  meshUrl,
  savePreset,
  startBatchRepair,
  startRepair,
  uploadStl,
} from "./services/api";
import type {
  FileEntry,
  PreviewMode,
  RepairPreset,
  RepairReport,
  RepairStrength,
} from "./types";

function extractMeshId(url: string): string {
  const parts = url.split("/");
  return parts[parts.length - 1] || "";
}

export default function App() {
  const [online, setOnline] = useState(false);
  const [files, setFiles] = useState<FileEntry[]>([]);
  const [selectedId, setSelectedId] = useState<string | null>(null);
  const [batchMode, setBatchMode] = useState(false);
  const [strength, setStrength] = useState<RepairStrength>("standard");
  const [presets, setPresets] = useState<RepairPreset[]>([]);
  const [previewMode, setPreviewMode] = useState<PreviewMode>("side-by-side");
  const [wireframe, setWireframe] = useState(false);
  const [uploadProgress, setUploadProgress] = useState<number | null>(null);
  const [busy, setBusy] = useState(false);
  const [exportBusy, setExportBusy] = useState(false);
  const [repairedId, setRepairedId] = useState<string | null>(null);
  const [lastJobId, setLastJobId] = useState<string | null>(null);
  const [completionModal, setCompletionModal] = useState<RepairReport | null>(null);
  const [previewRefreshKey, setPreviewRefreshKey] = useState(0);
  const lastCompletedJobRef = useRef<string | null>(null);

  const { progress, report, error, startPolling } = useRepairJob();

  const selected = files.find((f) => f.file_id === selectedId) ?? files[0] ?? null;

  useEffect(() => {
    const tick = async () => setOnline(await checkHealth());
    tick();
    const id = setInterval(tick, 5000);
    return () => clearInterval(id);
  }, []);

  useEffect(() => {
    listPresets().then(setPresets).catch(() => {});
  }, []);

  // After repair finishes: refresh preview, side-by-side, show results modal.
  useEffect(() => {
    if (!report?.repaired_stats || !report.job_id) return;
    if (lastCompletedJobRef.current === report.job_id) return;
    lastCompletedJobRef.current = report.job_id;

    if (report.repaired_mesh_url) {
      setRepairedId(extractMeshId(report.repaired_mesh_url));
    }
    setPreviewMode("side-by-side");
    setPreviewRefreshKey((k) => k + 1);
    setCompletionModal(report);
  }, [report]);

  const handleUpload = useCallback(
    async (incoming: File[]) => {
      if (!online) return;
      setBusy(true);
      try {
        const added: FileEntry[] = [];
        for (const file of incoming) {
          setUploadProgress(0);
          const resp = await uploadStl(file, setUploadProgress);
          added.push({
            file_id: resp.file_id,
            filename: file.name,
            stats: resp.stats,
            mesh_url: resp.mesh_url,
          });
        }
        setFiles((prev) => [...prev, ...added]);
        if (added.length && !selectedId) setSelectedId(added[0].file_id);
      } catch (e) {
        alert(e instanceof Error ? e.message : "Upload failed");
      } finally {
        setUploadProgress(null);
        setBusy(false);
      }
    },
    [online, selectedId]
  );

  const handleRepair = useCallback(async () => {
    if (!selected || !online) return;
    setBusy(true);
    setRepairedId(null);
    try {
      const { job_id, repaired_id } = await startRepair(selected.file_id, strength);
      setLastJobId(job_id);
      setRepairedId(repaired_id);
      startPolling(job_id);
    } catch (e) {
      alert(e instanceof Error ? e.message : "Repair failed to start");
    } finally {
      setBusy(false);
    }
  }, [selected, online, strength, startPolling]);

  const handleBatchRepair = useCallback(async () => {
    if (!files.length || !online) return;
    setBusy(true);
    try {
      const { job_id } = await startBatchRepair(
        files.map((f) => f.file_id),
        strength
      );
      setLastJobId(job_id);
      startPolling(job_id);
    } catch (e) {
      alert(e instanceof Error ? e.message : "Batch repair failed");
    } finally {
      setBusy(false);
    }
  }, [files, online, strength, startPolling]);

  const getRepairedExportId = useCallback(() => {
    return (
      repairedId ||
      (report?.repaired_mesh_url ? extractMeshId(report.repaired_mesh_url) : null) ||
      (completionModal?.repaired_mesh_url
        ? extractMeshId(completionModal.repaired_mesh_url)
        : null)
    );
  }, [repairedId, report, completionModal]);

  const handleExport = useCallback(async () => {
    const id = getRepairedExportId();
    if (!id) return;
    setExportBusy(true);
    try {
      const blob = await exportStl(id);
      const a = document.createElement("a");
      a.href = URL.createObjectURL(blob);
      const base = selected?.filename?.replace(/\.stl$/i, "") ?? "mesh";
      a.download = `repaired_${base}.stl`;
      a.click();
      URL.revokeObjectURL(a.href);
    } catch (e) {
      alert(e instanceof Error ? e.message : "Export failed");
    } finally {
      setExportBusy(false);
    }
  }, [getRepairedExportId, selected]);

  const handleExportReport = useCallback(() => {
    const data = report;
    if (!data) {
      alert("No repair report available");
      return;
    }
    const blob = new Blob([JSON.stringify(data, null, 2)], { type: "application/json" });
    const a = document.createElement("a");
    a.href = URL.createObjectURL(blob);
    a.download = `repair_report_${data.job_id.slice(0, 8)}.json`;
    a.click();
    URL.revokeObjectURL(a.href);
  }, [report]);

  const handleSavePreset = useCallback(async () => {
    const name = prompt("Preset name:");
    if (!name) return;
    const preset: RepairPreset = {
      id: crypto.randomUUID(),
      name,
      strength,
      description: `Strength: ${strength}`,
    };
    await savePreset(preset);
    setPresets(await listPresets());
  }, [strength]);

  const cacheSuffix = previewRefreshKey > 0 ? `?v=${previewRefreshKey}` : "";

  const originalUrl = selected ? `${meshUrl(selected.file_id)}${cacheSuffix}` : null;
  const repairedUrl = useMemo(() => {
    const id = report?.repaired_mesh_url
      ? extractMeshId(report.repaired_mesh_url)
      : repairedId;
    if (!id) return null;
    return `${meshUrl(id)}${cacheSuffix}`;
  }, [report, repairedId, cacheSuffix]);

  const repairProgressPct = progress ? Math.round(progress.progress * 100) : 0;

  return (
    <div className="app-layout">
      <header className="app-header">
        <h1>STL Repair</h1>
        <div className={`connection-status ${online ? "online" : ""}`}>
          <span className="dot" />
          {online ? "Backend connected" : "Backend offline — start Python API"}
        </div>
      </header>

      <aside className="sidebar">
        <DropZone
          onFiles={handleUpload}
          multiple={batchMode}
          disabled={!online || busy}
        />

        {uploadProgress !== null && (
          <section className="panel-section">
            <h3>Upload</h3>
            <div className="progress-bar">
              <div
                className="progress-bar-fill"
                style={{ width: `${Math.round(uploadProgress * 100)}%` }}
              />
            </div>
          </section>
        )}

        <section className="panel-section">
          <h3>Options</h3>
          <label style={{ fontSize: "0.8rem", color: "var(--text-secondary)" }}>
            <input
              type="checkbox"
              checked={batchMode}
              onChange={(e) => setBatchMode(e.target.checked)}
            />{" "}
            Batch repair mode
          </label>
          <div style={{ marginTop: 10 }}>
            <label style={{ fontSize: "0.8rem", color: "var(--text-secondary)" }}>
              Repair strength
            </label>
            <select
              className="strength-select"
              value={strength}
              onChange={(e) => setStrength(e.target.value as RepairStrength)}
            >
              <option value="minimal">Minimal — merge vertices & normals</option>
              <option value="standard">Standard — holes & manifold fix</option>
              <option value="aggressive">Aggressive — full cleanup + components</option>
            </select>
          </div>
          {presets.length > 0 && (
            <div style={{ marginTop: 8 }}>
              <select
                className="strength-select"
                onChange={(e) => {
                  const p = presets.find((x) => x.id === e.target.value);
                  if (p) setStrength(p.strength);
                }}
                defaultValue=""
              >
                <option value="" disabled>
                  Load preset…
                </option>
                {presets.map((p) => (
                  <option key={p.id} value={p.id}>
                    {p.name}
                  </option>
                ))}
              </select>
            </div>
          )}
          <div style={{ display: "flex", gap: 8, marginTop: 10, flexWrap: "wrap" }}>
            <button className="btn" type="button" onClick={handleSavePreset}>
              Save preset
            </button>
          </div>
        </section>

        {files.length > 0 && (
          <section className="panel-section">
            <h3>Files</h3>
            <ul className="file-list">
              {files.map((f) => (
                <li
                  key={f.file_id}
                  className={f.file_id === selected?.file_id ? "selected" : ""}
                  onClick={() => setSelectedId(f.file_id)}
                >
                  {f.filename}
                </li>
              ))}
            </ul>
          </section>
        )}

        <StatsPanel title="Original" stats={selected?.stats ?? null} />
        <StatsPanel title="Repaired" stats={report?.repaired_stats ?? null} />

        <section className="panel-section">
          <h3>Actions</h3>
          <div style={{ display: "flex", flexDirection: "column", gap: 8 }}>
            <button
              className="btn btn-primary"
              type="button"
              disabled={!selected || busy || !online}
              onClick={batchMode ? handleBatchRepair : handleRepair}
            >
              {batchMode ? "Batch repair all" : "Repair mesh"}
            </button>
            <button
              className="btn"
              type="button"
              disabled={!repairedUrl && !report}
              onClick={handleExport}
            >
              Export repaired STL
            </button>
            <button
              className="btn"
              type="button"
              disabled={!report}
              onClick={handleExportReport}
            >
              Export report (JSON)
            </button>
          </div>
        </section>

        {progress && progress.status === "running" && (
          <section className="panel-section">
            <h3>Progress</h3>
            <p style={{ margin: 0, fontSize: "0.85rem" }}>{progress.message}</p>
            <div className="progress-bar">
              <div className="progress-bar-fill" style={{ width: `${repairProgressPct}%` }} />
            </div>
          </section>
        )}

        {error && (
          <section className="panel-section" style={{ borderColor: "var(--error)" }}>
            <p style={{ margin: 0, color: "var(--error)", fontSize: "0.85rem" }}>{error}</p>
          </section>
        )}

        <RepairLogPanel log={report?.log ?? []} />
      </aside>

      <main className="main-panel">
        <div className="viewport-toolbar">
          <span style={{ fontSize: "0.8rem", color: "var(--text-secondary)" }}>Preview:</span>
          <div className="toggle-group">
            {(["original", "repaired", "side-by-side"] as PreviewMode[]).map((mode) => (
              <button
                key={mode}
                type="button"
                className={`btn ${previewMode === mode ? "active" : ""}`}
                onClick={() => setPreviewMode(mode)}
              >
                {mode === "side-by-side" ? "Side by side" : mode.charAt(0).toUpperCase() + mode.slice(1)}
              </button>
            ))}
          </div>
          <button
            type="button"
            className={`btn ${wireframe ? "active" : ""}`}
            onClick={() => setWireframe((w) => !w)}
          >
            Wireframe
          </button>
          <span style={{ fontSize: "0.75rem", color: "var(--text-secondary)", marginLeft: "auto" }}>
            LMB rotate · RMB pan · Scroll zoom
          </span>
        </div>

        <div className="viewport-container">
          {previewMode === "side-by-side" ? (
            <div className="viewport-split" key={`split-${previewRefreshKey}`}>
              <MeshViewer url={originalUrl} wireframe={wireframe} label="Original" color="#8899aa" />
              <MeshViewer url={repairedUrl} wireframe={wireframe} label="Repaired" color="#5b8def" />
            </div>
          ) : previewMode === "repaired" ? (
            <MeshViewer
              key={`rep-${previewRefreshKey}`}
              url={repairedUrl}
              wireframe={wireframe}
              label="Repaired"
            />
          ) : (
            <MeshViewer url={originalUrl} wireframe={wireframe} label="Original" />
          )}
        </div>
      </main>

      {completionModal && (
        <RepairCompleteModal
          report={completionModal}
          filename={selected?.filename}
          onExport={handleExport}
          onClose={() => setCompletionModal(null)}
          exportBusy={exportBusy}
        />
      )}
    </div>
  );
}
