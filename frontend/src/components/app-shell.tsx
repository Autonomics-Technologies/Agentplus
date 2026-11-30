"use client";

import Link from "next/link";
import { usePathname } from "next/navigation";
import type { ReactNode } from "react";

const links = [
  { href: "/", label: "Overview", icon: "◫", match: (path: string) => path === "/" },
  {
    href: "/team",
    label: "Team activity",
    icon: "◉",
    match: (path: string) => path.startsWith("/team") || path.startsWith("/employees"),
  },
  { href: "/agents", label: "Agents", icon: "◇", match: (path: string) => path.startsWith("/agents") },
  { href: "/analytics", label: "Analytics", icon: "▥", match: (path: string) => path.startsWith("/analytics") },
  { href: "/alerts", label: "Alerts", icon: "◎", match: (path: string) => path.startsWith("/alerts") },
];

export function AppShell({ children }: { children: ReactNode }) {
  const pathname = usePathname();

  return (
    <div className="min-h-screen bg-[#f6f8fb] text-slate-900 lg:flex">
      <aside className="border-b border-slate-200 bg-white lg:fixed lg:inset-y-0 lg:flex lg:w-64 lg:flex-col lg:border-b-0 lg:border-r">
        <div className="flex items-center justify-between px-5 py-5 lg:px-6">
          <Link className="flex items-center gap-3" href="/">
            <span className="flex size-9 items-center justify-center rounded-lg bg-[#123b5d] text-sm font-bold text-white">
              AP
            </span>
            <span>
              <span className="block text-sm font-semibold tracking-tight text-slate-900">AgentPulse</span>
              <span className="block text-[11px] text-slate-500">Usage intelligence</span>
            </span>
          </Link>
          <span className="rounded-md bg-blue-50 px-2 py-1 text-[10px] font-bold tracking-wider text-blue-700 lg:hidden">
            DEMO
          </span>
        </div>
        <nav className="flex gap-1 overflow-x-auto px-3 pb-3 lg:flex-1 lg:flex-col lg:px-3 lg:pt-5">
          <p className="hidden px-3 pb-2 text-[10px] font-bold uppercase tracking-[0.16em] text-slate-400 lg:block">
            Workspace
          </p>
          {links.map((link) => {
            const active = link.match(pathname);
            return (
              <Link
                key={link.href}
                href={link.href}
                className={`flex shrink-0 items-center gap-3 rounded-lg px-3 py-2.5 text-sm font-medium transition-colors ${
                  active
                    ? "bg-blue-50 text-[#154c74]"
                    : "text-slate-600 hover:bg-slate-50 hover:text-slate-900"
                }`}
              >
                <span className={`w-5 text-center text-base ${active ? "text-[#1a7197]" : "text-slate-400"}`}>
                  {link.icon}
                </span>
                {link.label}
              </Link>
            );
          })}
          <Link
            href="/demo-agent"
            className={`ml-auto flex shrink-0 items-center gap-2 rounded-lg px-3 py-2.5 text-sm font-semibold lg:ml-0 lg:mt-5 ${
              pathname.startsWith("/demo-agent")
                ? "bg-[#123b5d] text-white"
                : "bg-slate-900 text-white hover:bg-slate-700"
            }`}
          >
            <span>＋</span>
            Try demo agent
          </Link>
        </nav>
        <div className="hidden border-t border-slate-100 p-5 lg:block">
          <div className="rounded-lg bg-slate-50 p-3">
            <p className="text-xs font-semibold text-slate-700">Demo workspace</p>
            <p className="mt-1 text-[11px] leading-5 text-slate-500">
              Sample activity is illustrative. No employee conversation content is stored.
            </p>
          </div>
        </div>
      </aside>
      <div className="min-w-0 flex-1 lg:ml-64">
        <header className="sticky top-0 z-10 flex h-14 items-center justify-between border-b border-slate-200 bg-white/95 px-5 backdrop-blur sm:px-8">
          <p className="text-xs text-slate-500">Demo Company <span className="px-1 text-slate-300">/</span> Monitoring</p>
          <div className="flex items-center gap-3">
            <span className="hidden items-center gap-1.5 rounded-full border border-blue-100 bg-blue-50 px-2.5 py-1 text-[10px] font-bold tracking-wider text-blue-700 sm:inline-flex">
              <span className="size-1.5 rounded-full bg-blue-500" />
              DEMO DATA
            </span>
            <span className="flex size-8 items-center justify-center rounded-full bg-slate-100 text-xs font-semibold text-slate-600">
              DC
            </span>
          </div>
        </header>
        <main className="mx-auto w-full max-w-[1440px] px-4 py-6 sm:px-7 lg:px-9 lg:py-8">
          {children}
        </main>
      </div>
    </div>
  );
}
