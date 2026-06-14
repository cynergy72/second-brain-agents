"use client";

import { motion } from "framer-motion";

export function KpiCard({
  label,
  value,
  accent,
  hint,
}: {
  label: string;
  value: number | string;
  accent?: string;
  hint?: string;
}) {
  return (
    <motion.div
      initial={{ opacity: 0, y: 6 }}
      animate={{ opacity: 1, y: 0 }}
      className="card flex flex-col gap-1 px-5 py-4"
    >
      <span className="text-xs font-medium uppercase tracking-wide text-muted">{label}</span>
      <span className="text-3xl font-semibold tabular-nums" style={{ color: accent }}>
        {value}
      </span>
      {hint && <span className="text-[11px] text-muted">{hint}</span>}
    </motion.div>
  );
}
