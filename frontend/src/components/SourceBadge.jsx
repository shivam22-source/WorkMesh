import { FileText, GitBranch, Hash, Mail } from "lucide-react";

const SOURCE_STYLES = {
  DOCS: {
    label: "Docs",
    badge: "bg-indigo-50 text-indigo-700 border-indigo-200/80",
    Icon: FileText,
  },
  GITHUB: {
    label: "GitHub",
    badge: "bg-slate-100 text-slate-700 border-slate-200/80",
    Icon: GitBranch,
  },
  SLACK: {
    label: "Slack",
    badge: "bg-violet-50 text-violet-700 border-violet-200/80",
    Icon: Hash,
  },
  EMAIL: {
    label: "Email",
    badge: "bg-sky-50 text-sky-700 border-sky-200/80",
    Icon: Mail,
  },
};

export function SourceBadge({ sourceType }) {
  const key = String(sourceType || "DOCS").toUpperCase();
  const cfg = SOURCE_STYLES[key] || {
    label: key,
    badge: "bg-slate-100 text-slate-700 border-slate-200",
    Icon: FileText,
  };
  const { Icon } = cfg;
  return (
    <span
      className={`inline-flex items-center gap-1 px-2 py-0.5 rounded text-[11px] font-medium border ${cfg.badge}`}
    >
      <Icon className="w-3 h-3" />
      <span>{cfg.label}</span>
    </span>
  );
}
