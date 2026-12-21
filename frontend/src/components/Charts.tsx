import {
  Bar,
  BarChart,
  CartesianGrid,
  Cell,
  Legend,
  Line,
  LineChart,
  Pie,
  PieChart,
  ResponsiveContainer,
  Tooltip,
  XAxis,
  YAxis,
} from "recharts";
import type { InsightsSummary, TrendPoint } from "../types/maintenance";

const SEVERITY_COLORS: Record<string, string> = {
  low: "#10B981",
  medium: "#F59E0B",
  high: "#F97316",
  critical: "#E11D48",
};

export function TrendsChart({ data }: { data: TrendPoint[] }) {
  if (!data.length) {
    return (
      <div className="h-64 flex items-center justify-center text-sm text-slate-400">
        Upload reports to visualize monthly incident and downtime trends.
      </div>
    );
  }

  return (
    <div className="h-64 w-full">
      <ResponsiveContainer width="100%" height="100%">
        <LineChart data={data} margin={{ top: 8, right: 16, left: -10, bottom: 0 }}>
          <CartesianGrid strokeDasharray="3 3" stroke="#E2E8F0" />
          <XAxis dataKey="period" tick={{ fontSize: 12, fill: "#64748B" }} />
          <YAxis yAxisId="left" tick={{ fontSize: 12, fill: "#64748B" }} />
          <YAxis yAxisId="right" orientation="right" tick={{ fontSize: 12, fill: "#64748B" }} />
          <Tooltip
            contentStyle={{
              borderRadius: "8px",
              borderColor: "#E2E8F0",
              fontSize: "12px",
            }}
          />
          <Legend wrapperStyle={{ fontSize: "12px" }} />
          <Line
            yAxisId="left"
            type="monotone"
            dataKey="issue_count"
            name="Issues"
            stroke="#2563EB"
            strokeWidth={2.5}
            dot={{ r: 4 }}
          />
          <Line
            yAxisId="right"
            type="monotone"
            dataKey="downtime_hours"
            name="Downtime (hrs)"
            stroke="#E11D48"
            strokeWidth={2.5}
            dot={{ r: 4 }}
          />
        </LineChart>
      </ResponsiveContainer>
    </div>
  );
}

export function FailureModesChart({ summary }: { summary: InsightsSummary }) {
  const data = summary.failure_mode_breakdown.slice(0, 7);
  if (!data.length) {
    return (
      <div className="h-64 flex items-center justify-center text-sm text-slate-400">
        No failure modes classified yet.
      </div>
    );
  }

  return (
    <div className="h-64 w-full">
      <ResponsiveContainer width="100%" height="100%">
        <BarChart data={data} layout="vertical" margin={{ top: 4, right: 16, left: 20, bottom: 0 }}>
          <CartesianGrid strokeDasharray="3 3" stroke="#E2E8F0" horizontal={false} />
          <XAxis type="number" tick={{ fontSize: 12, fill: "#64748B" }} />
          <YAxis
            type="category"
            dataKey="label"
            width={110}
            tick={{ fontSize: 12, fill: "#334155" }}
          />
          <Tooltip
            contentStyle={{ borderRadius: "8px", borderColor: "#E2E8F0", fontSize: "12px" }}
          />
          <Bar dataKey="count" name="Occurrences" fill="#2563EB" radius={[0, 4, 4, 0]} />
        </BarChart>
      </ResponsiveContainer>
    </div>
  );
}

export function SeverityDonutChart({ summary }: { summary: InsightsSummary }) {
  const entries = Object.entries(summary.severity_breakdown)
    .filter(([, count]) => count > 0)
    .map(([name, value]) => ({
      name: name.charAt(0).toUpperCase() + name.slice(1),
      key: name,
      value,
    }));

  if (!entries.length) {
    return (
      <div className="h-64 flex items-center justify-center text-sm text-slate-400">
        No severity distribution data yet.
      </div>
    );
  }

  return (
    <div className="h-64 w-full">
      <ResponsiveContainer width="100%" height="100%">
        <PieChart>
          <Pie
            data={entries}
            dataKey="value"
            nameKey="name"
            cx="50%"
            cy="50%"
            innerRadius={56}
            outerRadius={86}
            paddingAngle={3}
          >
            {entries.map((entry) => (
              <Cell key={entry.key} fill={SEVERITY_COLORS[entry.key] ?? "#64748B"} />
            ))}
          </Pie>
          <Tooltip
            contentStyle={{ borderRadius: "8px", borderColor: "#E2E8F0", fontSize: "12px" }}
          />
          <Legend wrapperStyle={{ fontSize: "12px" }} />
        </PieChart>
      </ResponsiveContainer>
    </div>
  );
}

export function TopEquipmentChart({ summary }: { summary: InsightsSummary }) {
  const data = summary.top_equipment.slice(0, 6);
  if (!data.length) {
    return (
      <div className="h-64 flex items-center justify-center text-sm text-slate-400">
        No equipment downtime data yet.
      </div>
    );
  }

  return (
    <div className="h-64 w-full">
      <ResponsiveContainer width="100%" height="100%">
        <BarChart data={data} margin={{ top: 8, right: 16, left: -10, bottom: 0 }}>
          <CartesianGrid strokeDasharray="3 3" stroke="#E2E8F0" />
          <XAxis dataKey="equipment_id" tick={{ fontSize: 12, fill: "#334155" }} />
          <YAxis tick={{ fontSize: 12, fill: "#64748B" }} />
          <Tooltip
            contentStyle={{ borderRadius: "8px", borderColor: "#E2E8F0", fontSize: "12px" }}
          />
          <Bar dataKey="downtime_hours" name="Downtime (hrs)" fill="#0F172A" radius={[4, 4, 0, 0]} />
        </BarChart>
      </ResponsiveContainer>
    </div>
  );
}
