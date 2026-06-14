import { Check, X } from "lucide-react";
import { PIPELINE_STEPS } from "@/lib/utils";
import type { IngestionStep } from "@/lib/types";

const LABELS: Record<string, string> = {
  hash: "Hash",
  parse: "Parse",
  classify: "Classify",
  chunk: "Chunk",
  embed: "Embed",
  save: "Save",
  store: "Store",
};

export function PipelineStepper({ steps }: { steps: IngestionStep[] }) {
  const byName = new Map(steps.map((s) => [s.step_name, s]));
  const failed = steps.find((s) => s.step_status === "FAILED");

  return (
    <div className="flex flex-wrap items-center gap-1.5">
      {PIPELINE_STEPS.map((name, i) => {
        const step = byName.get(name);
        const done = step?.step_status === "OK";
        const isFailed =
          !!failed && !done && i === PIPELINE_STEPS.findIndex((n) => !byName.get(n));
        const color = done ? "var(--ok)" : isFailed ? "var(--err)" : "var(--border)";
        return (
          <div key={name} className="flex items-center gap-1.5">
            <span
              className="grid h-5 w-5 place-items-center rounded-full text-[10px]"
              style={{
                background: done
                  ? "color-mix(in srgb, var(--ok) 18%, transparent)"
                  : isFailed
                    ? "color-mix(in srgb, var(--err) 18%, transparent)"
                    : "var(--surface-2)",
                color,
              }}
            >
              {done ? <Check size={11} /> : isFailed ? <X size={11} /> : i + 1}
            </span>
            <span
              className="text-[11px]"
              style={{ color: done || isFailed ? "var(--fg)" : "var(--muted)" }}
            >
              {LABELS[name]}
            </span>
            {i < PIPELINE_STEPS.length - 1 && (
              <span className="mx-0.5 h-px w-4" style={{ background: "var(--border)" }} />
            )}
          </div>
        );
      })}
    </div>
  );
}
