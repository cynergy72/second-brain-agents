"use client";

import { usePathname } from "next/navigation";
import { Sidebar } from "@/components/layout/Sidebar";
import { Topbar } from "@/components/layout/Topbar";

const TITLES: Record<string, string> = {
  "/chat": "Chat",
  "/note": "New Note",
  "/projects": "Projects",
  "/templates": "Templates",
  "/documents": "Documents",
  "/inbox": "Inbox Monitor",
  "/categories": "Knowledge Map",
  "/failed": "Failed Files",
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
