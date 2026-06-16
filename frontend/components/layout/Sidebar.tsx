"use client";

import Link from "next/link";
import { usePathname } from "next/navigation";
import { useEffect, useState } from "react";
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
  BookOpenText,
  ClipboardList,
  Lightbulb,
  Network,
  PanelLeftClose,
  PanelLeftOpen,
  RotateCcwSquare,
} from "lucide-react";
import { cn } from "@/lib/utils";
import { useIngestionStream } from "@/lib/useIngestionStream";

const DEFAULT_WIDTH = 240;
const MIN_WIDTH = 208;
const MAX_WIDTH = 360;
const COLLAPSED_WIDTH = 72;

const NAV = [
  {
    label: "홈",
    items: [
      { href: "/chat", label: "대화", icon: MessageSquare },
      { href: "/review", label: "데일리 리뷰", icon: RotateCcwSquare },
    ],
  },
  {
    label: "지식",
    items: [
      { href: "/wiki", label: "위키", icon: BookOpenText },
      { href: "/documents", label: "문서", icon: FileText },
      { href: "/categories", label: "분류 지도", icon: FolderTree },
      { href: "/graph", label: "연결 그래프", icon: Network },
    ],
  },
  {
    label: "수집",
    items: [
      { href: "/note", label: "수집", icon: NotebookPen },
      { href: "/inbox", label: "수집함", icon: Inbox },
      { href: "/failed", label: "실패 항목", icon: AlertTriangle },
    ],
  },
  {
    label: "업무",
    items: [
      { href: "/projects", label: "프로젝트", icon: Briefcase },
      { href: "/tasks", label: "작업", icon: ClipboardList },
      { href: "/briefing", label: "브리핑", icon: Lightbulb },
    ],
  },
  {
    label: "산출물",
    items: [{ href: "/templates", label: "템플릿", icon: Table2 }],
  },
];

export function Sidebar() {
  const pathname = usePathname();
  const { live } = useIngestionStream();
  const [width, setWidth] = useState(DEFAULT_WIDTH);
  const [collapsed, setCollapsed] = useState(false);
  const [resizing, setResizing] = useState(false);

  useEffect(() => {
    const storedWidth = Number(localStorage.getItem("sidebar-width"));
    const storedCollapsed = localStorage.getItem("sidebar-collapsed") === "true";

    if (Number.isFinite(storedWidth)) {
      setWidth(clamp(storedWidth, MIN_WIDTH, MAX_WIDTH));
    }
    setCollapsed(storedCollapsed);
  }, []);

  useEffect(() => {
    localStorage.setItem("sidebar-width", String(width));
  }, [width]);

  useEffect(() => {
    localStorage.setItem("sidebar-collapsed", String(collapsed));
  }, [collapsed]);

  useEffect(() => {
    if (!resizing) return;

    const onPointerMove = (event: PointerEvent) => {
      setWidth(clamp(event.clientX, MIN_WIDTH, MAX_WIDTH));
    };
    const onPointerUp = () => setResizing(false);
    const previousCursor = document.body.style.cursor;
    const previousUserSelect = document.body.style.userSelect;

    document.body.style.cursor = "col-resize";
    document.body.style.userSelect = "none";
    window.addEventListener("pointermove", onPointerMove);
    window.addEventListener("pointerup", onPointerUp);

    return () => {
      document.body.style.cursor = previousCursor;
      document.body.style.userSelect = previousUserSelect;
      window.removeEventListener("pointermove", onPointerMove);
      window.removeEventListener("pointerup", onPointerUp);
    };
  }, [resizing]);

  const sidebarWidth = collapsed ? COLLAPSED_WIDTH : width;

  return (
    <aside
      className={cn(
        "relative flex shrink-0 flex-col border-r border-border bg-surface/60 px-3 py-5",
        collapsed && "items-center px-2",
      )}
      style={{ width: sidebarWidth }}
    >
      <div className={cn("mb-7 flex items-center gap-2", collapsed ? "flex-col" : "px-2")}>
        <Link
          href="/chat"
          className={cn("flex min-w-0 items-center gap-2.5", collapsed && "justify-center")}
          title={collapsed ? "Second Brain" : undefined}
        >
          <span className="grid h-9 w-9 shrink-0 place-items-center rounded-xl bg-[var(--accent-soft)]">
            <Brain size={18} className="text-[var(--accent)]" />
          </span>
          {!collapsed && (
            <div className="min-w-0 leading-tight">
              <div className="truncate text-sm font-semibold">Second Brain</div>
              <div className="truncate text-[11px] text-muted">자동 수집 지식 플랫폼</div>
            </div>
          )}
        </Link>
        <button
          type="button"
          onClick={() => setCollapsed((value) => !value)}
          className={cn(
            "grid h-8 w-8 shrink-0 place-items-center rounded-lg border border-border bg-surface-2 text-muted transition-colors hover:text-fg",
            !collapsed && "ml-auto",
          )}
          aria-label={collapsed ? "메뉴 펼치기" : "메뉴 아이콘만 표시"}
          title={collapsed ? "메뉴 펼치기" : "메뉴 아이콘만 표시"}
        >
          {collapsed ? <PanelLeftOpen size={16} /> : <PanelLeftClose size={16} />}
        </button>
      </div>

      <nav className={cn("flex flex-col", collapsed ? "w-full gap-2" : "gap-4")}>
        {NAV.map((group) => (
          <div key={group.label}>
            {!collapsed && (
              <div className="mb-1.5 px-3 text-[10px] font-semibold uppercase tracking-wider text-muted">
                {group.label}
              </div>
            )}
            <div className="flex flex-col gap-1">
              {group.items.map(({ href, label, icon: Icon }) => {
                const active = pathname === href || (pathname === "/" && href === "/chat");
                return (
                  <Link
                    key={href}
                    href={href}
                    title={collapsed ? label : undefined}
                    className={cn(
                      "group flex items-center rounded-xl text-sm transition-colors",
                      collapsed ? "h-10 justify-center px-0" : "gap-3 px-3 py-2.5",
                      active
                        ? "bg-[var(--accent-soft)] text-fg"
                        : "text-muted hover:bg-surface-2 hover:text-fg",
                    )}
                  >
                    <Icon
                      size={17}
                      className={active ? "text-[var(--accent)]" : "text-muted group-hover:text-fg"}
                    />
                    {!collapsed && <span className="truncate">{label}</span>}
                  </Link>
                );
              })}
            </div>
          </div>
        ))}
      </nav>

      <div
        className={cn(
          "mt-auto rounded-xl border border-border bg-surface-2",
          collapsed ? "grid h-10 w-10 place-items-center" : "px-3 py-2.5",
        )}
        title={collapsed ? `Watcher ${live ? "live" : "offline"}` : undefined}
      >
        <div className={cn("flex items-center gap-2 text-xs", collapsed && "justify-center")}>
          <span
            className={cn("h-2 w-2 rounded-full", live && "pulse-dot")}
            style={{ background: live ? "var(--ok)" : "var(--slate)" }}
          />
          {!collapsed && (
            <>
              <span className="text-muted">Watcher</span>
              <span className="ml-auto font-medium" style={{ color: live ? "var(--ok)" : "var(--slate)" }}>
                {live ? "live" : "offline"}
              </span>
            </>
          )}
        </div>
      </div>

      {!collapsed && (
        <button
          type="button"
          onPointerDown={(event) => {
            event.preventDefault();
            setResizing(true);
          }}
          className={cn(
            "absolute -right-1 top-0 h-full w-2 cursor-col-resize transition-colors hover:bg-[var(--accent-soft)]",
            resizing && "bg-[var(--accent-soft)]",
          )}
          aria-label="사이드바 폭 조절"
          title="사이드바 폭 조절"
        />
      )}
    </aside>
  );
}

function clamp(value: number, min: number, max: number) {
  return Math.min(Math.max(value, min), max);
}
