import { ExternalLink, Trash2, X } from "lucide-react";
import { api } from "../api/client";
import type { ReportDetail } from "../types/maintenance";
import { FailureModeTag, SeverityBadge } from "./StatusBadge";

interface ReportDrawerProps {
  report: ReportDetail | null;
  onClose: () => void;
  onDelete: (id: number) => void;
}

export function ReportDrawer({ report, onClose, onDelete }: ReportDrawerProps) {
  if (!report) return null;

  const actions = report.recommended_actions
    .split("\n")
    .map((line) => line.trim())
    .filter(Boolean);

  return (
    <div className="fixed inset-0 z-50 flex justify-end bg-slate-950/40 backdrop-blur-xs">
      <div className="bg-white w-full max-w-2xl h-full overflow-y-auto shadow-2xl border-l border-slate-200 flex flex-col">
        <div className="sticky top-0 bg-white border-b border-slate-200 px-6 py-4 flex items-start justify-between gap-4">
          <div className="min-w-0">
            <h2 className="text-base font-semibold text-slate-900 truncate">{report.filename}</h2>
            <p className="mt-1 text-xs text-slate-500">
              {report.facility ?? "Unknown facility"} · {report.technician ?? "Unknown technician"}{" "}
              · {report.report_date ?? "Undated"} · {report.page_count} page(s)
            </p>
          </div>
          <div className="flex items-center gap-2 shrink-0">
            <a
              href={api.getReportFileUrl(report.id)}
              target="_blank"
              rel="noreferrer"
              className="inline-flex items-center gap-1 rounded-md border border-slate-200 px-2.5 py-1.5 text-xs font-medium text-slate-700 hover:bg-slate-50"
            >
              <ExternalLink className="h-3.5 w-3.5" />
              PDF
            </a>
            <button
              onClick={() => onDelete(report.id)}
              className="inline-flex items-center gap-1 rounded-md border border-rose-200 px-2.5 py-1.5 text-xs font-medium text-rose-600 hover:bg-rose-50"
            >
              <Trash2 className="h-3.5 w-3.5" />
              Delete
            </button>
            <button onClick={onClose} className="rounded-md p-1.5 text-slate-400 hover:bg-slate-100">
              <X className="h-5 w-5" />
            </button>
          </div>
        </div>

        <div className="p-6 space-y-6">
          <section className="rounded-xl bg-blue-50/70 border border-blue-100 p-4">
            <div className="flex items-center justify-between gap-2 mb-2">
              <h3 className="text-xs font-semibold uppercase tracking-wide text-blue-700">
                AI Executive Summary
              </h3>
              <div className="flex items-center gap-2">
                <span className="rounded bg-white px-2 py-0.5 text-[11px] font-mono text-slate-600 border border-blue-100">
                  {report.llm_provider_used}
                </span>
                <SeverityBadge severity={report.overall_severity} />
              </div>
            </div>
            <p className="text-sm leading-relaxed text-slate-800">{report.ai_summary}</p>
          </section>

          {actions.length > 0 ? (
            <section>
              <h3 className="text-xs font-semibold uppercase tracking-wide text-slate-500 mb-2">
                Recommended Engineering Actions
              </h3>
              <ul className="list-disc pl-5 space-y-1.5 text-sm text-slate-700">
                {actions.map((action, idx) => (
                  <li key={idx}>{action}</li>
                ))}
              </ul>
            </section>
          ) : null}

          <section>
            <h3 className="text-xs font-semibold uppercase tracking-wide text-slate-500 mb-3">
              Extracted Equipment Issues ({report.issues.length})
            </h3>
            <div className="space-y-3">
              {report.issues.map((issue) => (
                <div key={issue.id} className="card p-4 space-y-2">
                  <div className="flex flex-wrap items-center justify-between gap-2">
                    <div className="flex items-center gap-2">
                      <span className="rounded bg-slate-900 px-2 py-0.5 text-xs font-mono text-white">
                        {issue.equipment_id}
                      </span>
                      <span className="text-sm font-semibold text-slate-900">
                        {issue.issue_title}
                      </span>
                    </div>
                    <div className="flex items-center gap-2">
                      <FailureModeTag mode={issue.failure_mode} />
                      <SeverityBadge severity={issue.severity} />
                    </div>
                  </div>
                  <p className="text-xs text-slate-500">
                    {issue.equipment_name}
                    {issue.component ? ` · Component: ${issue.component}` : ""} · Downtime:{" "}
                    <strong className="text-slate-700">{issue.downtime_hours.toFixed(1)}h</strong>
                  </p>
                  <p className="text-sm text-slate-700">{issue.description}</p>
                  {issue.root_cause ? (
                    <p className="text-xs text-slate-600">
                      <span className="font-semibold">Root cause:</span> {issue.root_cause}
                    </p>
                  ) : null}
                  {issue.action_taken ? (
                    <p className="text-xs text-slate-600">
                      <span className="font-semibold">Action taken:</span> {issue.action_taken}
                    </p>
                  ) : null}
                </div>
              ))}
            </div>
          </section>
        </div>
      </div>
    </div>
  );
}
