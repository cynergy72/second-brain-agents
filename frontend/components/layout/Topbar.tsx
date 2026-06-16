"use client";

import { Moon, Sun, Activity } from "lucide-react";
import { useEffect, useState } from "react";
import { useQuery } from "@tanstack/react-query";
import { api } from "@/lib/api";

export function Topbar({ title }: { title: string }) {
  const [theme, setTheme] = useState<"dark" | "light">("dark");
  const { data: stats } = useQuery({
    queryKey: ["stats"],
    queryFn: api.stats,
    refetchInterval: 5000,
  });

  useEffect(() => {
    const t = (localStorage.getItem("theme") as "dark" | "light") || "dark";
    setTheme(t);
  }, []);

  const toggle = () => {
    const next = theme === "dark" ? "light" : "dark";
    setTheme(next);
    document.documentElement.setAttribute("data-theme", next);
    localStorage.setItem("theme", next);
  };

  return (
    <header className="flex h-16 shrink-0 items-center justify-between border-b border-border px-7">
      <h1 className="text-lg font-semibold">{title}</h1>
      <div className="flex items-center gap-3">
        {stats && stats.processing > 0 && (
          <div className="flex items-center gap-2 rounded-full border border-border bg-surface-2 px-3 py-1.5 text-xs">
            <Activity size={13} className="text-[var(--warn)]" />
            <span className="text-muted">처리 중</span>
            <span className="font-semibold">{stats.processing}</span>
          </div>
        )}
        {stats && stats.failed > 0 && (
          <div className="flex items-center gap-2 rounded-full border border-border bg-surface-2 px-3 py-1.5 text-xs">
            <Activity size={13} style={{ color: "var(--err)" }} />
            <span className="text-muted">실패</span>
            <span className="font-semibold" style={{ color: "var(--err)" }}>
              {stats.failed}
            </span>
          </div>
        )}
        <button
          onClick={toggle}
          className="grid h-9 w-9 place-items-center rounded-xl border border-border bg-surface-2 text-muted transition-colors hover:text-fg"
          aria-label="theme toggle"
        >
          {theme === "dark" ? <Sun size={16} /> : <Moon size={16} />}
        </button>
      </div>
    </header>
  );
}
