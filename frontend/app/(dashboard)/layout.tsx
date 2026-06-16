"use client";

import { usePathname } from "next/navigation";
import { Sidebar } from "@/components/layout/Sidebar";
import { Topbar } from "@/components/layout/Topbar";

const TITLES: Record<string, string> = {
  "/chat": "대화",
  "/wiki": "위키",
  "/briefing": "브리핑",
  "/tasks": "작업",
  "/review": "데일리 리뷰",
  "/graph": "연결 그래프",
  "/note": "수집",
  "/projects": "프로젝트",
  "/templates": "템플릿",
  "/documents": "문서",
  "/inbox": "수집함",
  "/categories": "분류 지도",
  "/failed": "실패 항목",
};

export default function DashboardLayout({ children }: { children: React.ReactNode }) {
  const pathname = usePathname();
  const title = TITLES[pathname] ?? "Second Brain";
  return (
    <div className="flex h-screen overflow-hidden">
      <Sidebar />
      <div className="flex min-w-0 flex-1 flex-col">
        <Topbar title={title} />
        <main className="flex-1 overflow-y-auto px-7 py-6">{children}</main>
      </div>
    </div>
  );
}
