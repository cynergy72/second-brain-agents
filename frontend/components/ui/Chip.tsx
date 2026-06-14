import { cn } from "@/lib/utils";

export function Chip({
  children,
  active,
  onClick,
  className,
}: {
  children: React.ReactNode;
  active?: boolean;
  onClick?: () => void;
  className?: string;
}) {
  return (
    <button
      onClick={onClick}
      className={cn(
        "rounded-full border px-3 py-1 text-xs font-medium transition-colors",
        active
          ? "border-transparent bg-[var(--accent-soft)] text-[var(--accent)]"
          : "border-border bg-surface-2 text-muted hover:text-fg",
        !onClick && "cursor-default",
        className,
      )}
    >
      {children}
    </button>
  );
}

export function Importance({ value }: { value: number | null }) {
  const v = value ?? 0;
  return (
    <span className="inline-flex gap-0.5" title={`importance ${v}/5`}>
      {[1, 2, 3, 4, 5].map((i) => (
        <span
          key={i}
          className="h-1.5 w-1.5 rounded-full"
          style={{ background: i <= v ? "var(--accent)" : "var(--border)" }}
        />
      ))}
    </span>
  );
}
