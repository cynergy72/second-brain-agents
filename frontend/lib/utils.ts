import { clsx, type ClassValue } from "clsx";
import { twMerge } from "tailwind-merge";
import type { IngestStatus } from "./types";

export function cn(...inputs: ClassValue[]) {
  return twMerge(clsx(inputs));
}

export const STATUS_META: Record<
  IngestStatus,
  { label: string; color: string; dot: string }
> = {
  DETECTED: { label: "Detected", color: "var(--info)", dot: "var(--info)" },
  PROCESSING: { label: "Processing", color: "var(--warn)", dot: "var(--warn)" },
  COMPLETED: { label: "Completed", color: "var(--ok)", dot: "var(--ok)" },
  FAILED: { label: "Failed", color: "var(--err)", dot: "var(--err)" },
  DUPLICATED: { label: "Duplicated", color: "var(--slate)", dot: "var(--slate)" },
  SKIPPED: { label: "Skipped", color: "var(--slate)", dot: "var(--slate)" },
};

export const PIPELINE_STEPS = [
  "hash",
  "parse",
  "classify",
  "chunk",
  "embed",
  "save",
  "store",
] as const;

export function fmtTime(iso: string | null): string {
  if (!iso) return "—";
  const d = new Date(iso);
  return d.toLocaleTimeString("ko-KR", {
    hour: "2-digit",
    minute: "2-digit",
    second: "2-digit",
  });
}

export function fmtDuration(start: string | null, end: string | null): string {
  if (!start || !end) return "—";
  const ms = new Date(end).getTime() - new Date(start).getTime();
  if (ms < 0) return "—";
  return `${(ms / 1000).toFixed(1)}s`;
}

export function fmtBytes(n: number | null): string {
  if (n == null) return "—";
  if (n < 1024) return `${n} B`;
  if (n < 1024 * 1024) return `${(n / 1024).toFixed(1)} KB`;
  return `${(n / 1024 / 1024).toFixed(1)} MB`;
}
