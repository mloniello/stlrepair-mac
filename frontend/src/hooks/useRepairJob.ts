/**
 * Polls async repair job progress until completion or failure.
 */

import { useCallback, useEffect, useRef, useState } from "react";
import { pollRepairProgress } from "../services/api";
import type { ProgressResponse, RepairReport } from "../types";

export function useRepairJob() {
  const [progress, setProgress] = useState<ProgressResponse | null>(null);
  const [report, setReport] = useState<RepairReport | null>(null);
  const [error, setError] = useState<string | null>(null);
  const timerRef = useRef<number | null>(null);

  const stopPolling = useCallback(() => {
    if (timerRef.current) {
      window.clearInterval(timerRef.current);
      timerRef.current = null;
    }
  }, []);

  const startPolling = useCallback(
    (jobId: string) => {
      stopPolling();
      setProgress(null);
      setReport(null);
      setError(null);

      const poll = async () => {
        try {
          const resp = await pollRepairProgress(jobId);
          setProgress(resp);
          if (resp.status === "completed" && resp.report) {
            setReport(resp.report);
            stopPolling();
          } else if (resp.status === "failed") {
            setError(resp.error || "Repair failed");
            stopPolling();
          }
        } catch (e) {
          setError(e instanceof Error ? e.message : "Poll failed");
          stopPolling();
        }
      };

      poll();
      timerRef.current = window.setInterval(poll, 400);
    },
    [stopPolling]
  );

  useEffect(() => () => stopPolling(), [stopPolling]);

  return { progress, report, error, startPolling, stopPolling };
}
