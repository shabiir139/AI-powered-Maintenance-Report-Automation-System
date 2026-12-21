import type { ReactNode } from "react";
import {
  Activity,
  Download,
  FileText,
  LayoutDashboard,
  Repeat2,
  Upload,
  Wrench,
} from "lucide-react";
import { api } from "../api/client";

export type NavTab = "overview" | "reports" | "recurring" | "ml";

interface LayoutProps {
  activeTab: NavTab;
  onSelectTab: (tab: NavTab) => void;
  onOpenUpload: () => void;
  children: ReactNode;
  modelVersion?: string | null;
}

const NAV_ITEMS: Array<{ id: NavTab; label: string; icon: typeof LayoutDashboard }> = [
  { id: "overview", label: "Overview", icon: LayoutDashboard },
  { id: "reports", label: "Reports", icon: FileText },
  { id: "recurring", label: "Recurring Issues", icon: Repeat2 },
  { id: "ml", label: "ML Pipeline", icon: Activity },
];

export function Layout({
  activeTab,
  onSelectTab,
  onOpenUpload,
  children,
  modelVersion,
}: LayoutProps) {
  return (
    <div className="min-h-screen flex bg-slate-50">
      <aside className="hidden md:flex md:w-64 md:flex-col bg-slate-950 text-slate-100 shrink-0">
        <div className="h-16 px-5 flex items-center gap-3 border-b border-slate-800/80">
          <div className="h-9 w-9 rounded-lg bg-brand-600 flex items-center justify-center">
            <Wrench className="h-5 w-5 text-white" />
          </div>
          <div>
            <p className="text-sm font-semibold tracking-tight leading-tight">MaintainAI</p>
            <p className="text-[11px] text-slate-400">Reliability Intelligence</p>
          </div>
        </div>

        <nav className="flex-1 p-3 space-y-1">
          {NAV_ITEMS.map(({ id, label, icon: Icon }) => {
            const active = activeTab === id;
            return (
              <button
                key={id}
                onClick={() => onSelectTab(id)}
                className={`w-full flex items-center gap-3 rounded-lg px-3 py-2.5 text-sm font-medium transition-colors ${
                  active
                    ? "bg-brand-600 text-white"
                    : "text-slate-300 hover:bg-slate-800/70 hover:text-white"
                }`}
              >
                <Icon className="h-4 w-4" />
                {label}
              </button>
            );
          })}
        </nav>

        <div className="p-4 border-t border-slate-800/80 space-y-3">
          <a
            href={api.getPowerBiExportUrl()}
            className="w-full flex items-center justify-center gap-2 rounded-lg border border-slate-700 px-3 py-2 text-xs font-medium text-slate-200 hover:bg-slate-800 transition-colors"
          >
            <Download className="h-3.5 w-3.5" />
            Export Power BI CSV
          </a>
          <div className="text-[11px] text-slate-400 leading-relaxed">
            <p className="text-slate-500 uppercase tracking-wider font-medium">Active Model</p>
            <p className="font-mono text-slate-300 truncate">{modelVersion ?? "awaiting data"}</p>
          </div>
        </div>
      </aside>

      <div className="flex-1 flex flex-col min-w-0">
        <header className="h-16 bg-white border-b border-slate-200 px-4 sm:px-6 flex items-center justify-between gap-4 sticky top-0 z-20">
          <div className="flex items-center gap-3 min-w-0">
            <h1 className="text-base sm:text-lg font-semibold text-slate-900 truncate">
              {NAV_ITEMS.find((item) => item.id === activeTab)?.label}
            </h1>
            <div className="flex md:hidden items-center gap-1 ml-2">
              {NAV_ITEMS.map(({ id, icon: Icon, label }) => (
                <button
                  key={id}
                  onClick={() => onSelectTab(id)}
                  title={label}
                  className={`p-2 rounded-md ${
                    activeTab === id ? "bg-brand-50 text-brand-600" : "text-slate-500"
                  }`}
                >
                  <Icon className="h-4 w-4" />
                </button>
              ))}
            </div>
          </div>

          <div className="flex items-center gap-2.5 shrink-0">
            <a
              href={api.getPowerBiExportUrl()}
              className="hidden sm:inline-flex items-center gap-1.5 rounded-lg border border-slate-200 bg-white px-3 py-2 text-xs font-medium text-slate-700 hover:bg-slate-50"
            >
              <Download className="h-3.5 w-3.5" />
              Power BI CSV
            </a>
            <button
              onClick={onOpenUpload}
              className="inline-flex items-center gap-2 rounded-lg bg-brand-600 px-3.5 py-2 text-xs sm:text-sm font-medium text-white shadow-sm hover:bg-brand-700 transition-colors"
            >
              <Upload className="h-4 w-4" />
              Upload PDF
            </button>
          </div>
        </header>

        <main className="flex-1 p-4 sm:p-6 max-w-7xl w-full mx-auto">{children}</main>
      </div>
    </div>
  );
}
