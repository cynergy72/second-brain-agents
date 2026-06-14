import { STATUS_META } from "@/lib/utils";
import type { IngestStatus } from "@/lib/types";

export function StatusBadge({ status }: { status: IngestStatus | null }) {
  if (!status) return <span className="text-muted">—</span>;
  const meta = STATUS_META[status] ?? STATUS_META.DETECTED;
  const isProcessing = status === "PROCESSING" || status === "DETECTED";
  return (
    <span
      className="inline-flex items-center gap-1.5 rounded-full px-2.5 py-1 text-xs font-medium"
      style={{ background: `color-mix(in srgb, ${meta.color} 14%, transparent)`, color: meta.color }}
    >
      <span
        className={`h-1.5 w-1.5 rounded-full ${isProcessing ? "pulse-dot" : ""}`}
        style={{ background: meta.dot }}
      />
      {meta.label}
    </span>
  );
}
