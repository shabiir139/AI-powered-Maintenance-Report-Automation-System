import { useState } from "react";
import { FileText, Search, Trash2 } from "lucide-react";
import type { ReportListItem } from "../types/maintenance";
import { SeverityBadge } from "../components/StatusBadge";

interface ReportsPageProps {
  reports: ReportListItem[];
  onSelectReport: (id: number) => void;
  onDeleteReport: (id: number) => void;
  onOpenUpload: () => void;
}

export function ReportsPage({
  reports,
  onSelectReport,
  onDeleteReport,
  onOpenUpload,
}: ReportsPageProps) {
  const [search, setSearch] = useState("");
  const [severityFilter, setSeverityFilter] = useState("all");

  const filtered = reports.filter((r) => {
    const matchesSeverity = severityFilter === "all" || r.overall_severity === severityFilter;
    const q = search.trim().toLowerCase();
    const matchesQuery =
      !q ||
      r.filename.toLowerCase().includes(q) ||
      r.ai_summary.toLowerCase().includes(q) ||
      (r.facility ?? "").toLowerCase().includes(q);
    return matchesSeverity && matchesQuery;
  });

  return (
    <div className="space-y-5">
      <div className="flex flex-wrap items-center justify-between gap-3">
        <div className="relative flex-1 min-w-[220px] max-w-md">
          <Search className="h-4 w-4 text-slate-400 absolute left-3 top-1/2 -translate-y-1/2" />
          <input
            type="text"
            value={search}
            onChange={(e) => setSearch(e.target.value)}
            placeholder="Search reports, facilities, or AI summaries..."
            className="w-full rounded-lg border border-slate-200 bg-white pl-9 pr-3 py-2 text-sm focus:border-brand-500 focus:outline-none focus:ring-2 focus:ring-brand-500/20"
          />
        </div>

        <select
          value={severityFilter}
          onChange={(e) => setSeverityFilter(e.target.value)}
          className="rounded-lg border border-slate-200 bg-white px-3 py-2 text-sm text-slate-700 focus:border-brand-500 focus:outline-none"
        >
          <option value="all">All Severities</option>
          <option value="critical">Critical</option>
          <option value="high">High</option>
          <option value="medium">Medium</option>
          <option value="low">Low</option>
        </select>
      </div>

      {filtered.length === 0 ? (
        <div className="card p-10 text-center space-y-3">
          <FileText className="h-8 w-8 text-slate-300 mx-auto" />
          <p className="text-sm font-medium text-slate-700">No maintenance reports found</p>
          <p className="text-xs text-slate-500">
            Upload PDF maintenance reports to extract faults and generate AI summaries.
          </p>
          <button
            onClick={onOpenUpload}
            className="inline-flex items-center rounded-lg bg-brand-600 px-4 py-2 text-xs font-medium text-white hover:bg-brand-700"
          >
            Upload PDF Report
          </button>
        </div>
      ) : (
        <div className="card overflow-hidden">
          <div className="overflow-x-auto">
            <table className="w-full text-sm text-left">
              <thead className="bg-slate-50 text-xs uppercase text-slate-500 border-b border-slate-200">
                <tr>
                  <th className="py-3 px-4 font-medium">Report</th>
                  <th className="py-3 px-4 font-medium">Facility / Date</th>
                  <th className="py-3 px-4 font-medium">Severity</th>
                  <th className="py-3 px-4 font-medium text-right">Issues</th>
                  <th className="py-3 px-4 font-medium text-right">Downtime</th>
                  <th className="py-3 px-4 font-medium">LLM</th>
                  <th className="py-3 px-4 font-medium text-right">Action</th>
                </tr>
              </thead>
              <tbody className="divide-y divide-slate-100">
                {filtered.map((report) => (
                  <tr
                    key={report.id}
                    onClick={() => onSelectReport(report.id)}
                    className="hover:bg-slate-50 cursor-pointer transition-colors"
                  >
                    <td className="py-3.5 px-4 max-w-xs">
                      <p className="font-medium text-slate-900 truncate">{report.filename}</p>
                      <p className="text-xs text-slate-500 line-clamp-1 mt-0.5">
                        {report.ai_summary}
                      </p>
                    </td>
                    <td className="py-3.5 px-4 whitespace-nowrap text-xs text-slate-600">
                      <p className="font-medium text-slate-800">{report.facility ?? "—"}</p>
                      <p className="text-slate-500">{report.report_date ?? "Undated"}</p>
                    </td>
                    <td className="py-3.5 px-4 whitespace-nowrap">
                      <SeverityBadge severity={report.overall_severity} />
                    </td>
                    <td className="py-3.5 px-4 text-right font-medium text-slate-800">
                      {report.issue_count}
                    </td>
                    <td className="py-3.5 px-4 text-right font-medium text-rose-600">
                      {report.total_downtime_hours.toFixed(1)}h
                    </td>
                    <td className="py-3.5 px-4 whitespace-nowrap">
                      <span className="rounded bg-slate-100 px-2 py-0.5 text-[11px] font-mono text-slate-600">
                        {report.llm_provider_used}
                      </span>
                    </td>
                    <td className="py-3.5 px-4 text-right">
                      <button
                        onClick={(e) => {
                          e.stopPropagation();
                          onDeleteReport(report.id);
                        }}
                        title="Delete report"
                        className="rounded-md p-1.5 text-slate-400 hover:bg-rose-50 hover:text-rose-600"
                      >
                        <Trash2 className="h-4 w-4" />
                      </button>
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        </div>
      )}
    </div>
  );
}
