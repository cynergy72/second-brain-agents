"use client";

import Link from "next/link";
import { usePathname } from "next/navigation";
import {
  MessageSquare,
  FileText,
  Inbox,
  FolderTree,
  AlertTriangle,
  Brain,
  NotebookPen,
  Table2,
  Briefcase,
} from "lucide-react";
import { cn } from "@/lib/utils";
import { useIngestionStream } from "@/lib/useIngestionStream";

const NAV = [
  { href: "/chat", label: "Chat", icon: MessageSquare },
  { href: "/note", label: "New Note", icon: NotebookPen },
  { href: "/projects", label: "Projects", icon: Briefcase },
  { href: "/templates", label: "Templates", icon: Table2 },
  { href: "/documents", label: "Documents", icon: FileText },
  { href: "/inbox", label: "Inbox Monitor", icon: Inbox },
  { href: "/categories", label: "Knowledge Map", icon: FolderTree },
  { href: "/failed", label: "Failed Files", icon: AlertTriangle },
];

export function Sidebar() {
  const pathname = usePathname();
  const { live } = useIngestionStream();

  return (
    <aside className="flex w-60 shrink-0 flex-col border-r border-border bg-surface/60 px-3 py-5">
      <Link href="/chat" className="mb-7 flex items-center gap-2.5 px-2">
        <span className="grid h-9 w-9 place-items-center rounded-xl bg-[var(--accent-soft)]">
          <Brain size={18} className="text-[var(--accent)]" />
        </span>
        <div className="leading-tight">
          <div className="text-sm font-semibold">Second Brain</div>
          <div className="text-[11px] text-muted">자동 수집 지식 플랫폼</div>
        </div>
      </Link>

      <nav className="flex flex-col gap-1">
        {NAV.map(({ href, label, icon: Icon }) => {
          const active = pathname === href || (pathname === "/" && href === "/chat");
          return (
            <Link
              key={href}
              href={href}
              className={cn(
                "group flex items-center gap-3 rounded-xl px-3 py-2.5 text-sm transition-colors",
                active
                  ? "bg-[var(--accent-soft)] text-fg"
                  : "text-muted hover:bg-surface-2 hover:text-fg",
              )}
            >
              <Icon
                size={17}
                className={active ? "text-[var(--accent)]" : "text-muted group-hover:text-fg"}
              />
              {label}
            </Link>
          );
        })}
      </nav>

      <div className="mt-auto rounded-xl border border-border bg-surface-2 px-3 py-2.5">
        <div className="flex items-center gap-2 text-xs">
          <span
            className={cn("h-2 w-2 rounded-full", live && "pulse-dot")}
            style={{ background: live ? "var(--ok)" : "var(--slate)" }}
          />
          <span className="text-muted">Watcher</span>
          <span className="ml-auto font-medium" style={{ color: live ? "var(--ok)" : "var(--slate)" }}>
            {live ? "live" : "offline"}
          </span>
        </div>
      </div>
    </aside>
  );
}
