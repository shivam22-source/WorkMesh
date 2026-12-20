import { ExternalLink, X } from "lucide-react";
import { SourceBadge } from "./SourceBadge";

export function PreviewModal({ item, onClose }) {
  if (!item) return null;

  const url = item.url || item.sourceUrl || "";
  const isHttpUrl = /^https?:\/\//i.test(url);

  return (
    <div
      className="fixed inset-0 z-50 flex items-center justify-center p-4 bg-slate-900/40 backdrop-blur-[1px]"
      onClick={onClose}
    >
      <div
        className="bg-white rounded-2xl border border-slate-200 shadow-xl max-w-xl w-full overflow-hidden fade-in"
        onClick={(e) => e.stopPropagation()}
      >
        <div className="px-5 py-4 border-b border-slate-100 flex items-center justify-between gap-3">
          <div className="flex items-center gap-2.5 min-w-0">
            <SourceBadge sourceType={item.sourceType} />
            <h3 className="text-sm font-semibold text-slate-900 truncate">{item.title}</h3>
          </div>
          <button
            type="button"
            onClick={onClose}
            aria-label="Close preview"
            className="p-1 rounded-md text-slate-400 hover:text-slate-700 hover:bg-slate-100"
          >
            <X className="w-4 h-4" />
          </button>
        </div>

        <div className="p-5 space-y-4">
          {url && (
            <div className="flex items-center justify-between gap-2 text-xs text-slate-500">
              <span className="truncate font-mono text-[11px]">{url}</span>
              {isHttpUrl && (
                <a
                  href={url}
                  target="_blank"
                  rel="noreferrer"
                  className="inline-flex items-center gap-1 text-indigo-600 hover:text-indigo-700 font-medium shrink-0"
                >
                  <span>Open</span>
                  <ExternalLink className="w-3 h-3" />
                </a>
              )}
            </div>
          )}

          <div className="text-[13px] text-slate-700 leading-relaxed bg-slate-50 border border-slate-200/70 rounded-xl p-4 font-mono whitespace-pre-wrap max-h-80 overflow-y-auto">
            {item.snippet || "No snippet text available."}
          </div>
        </div>

        <div className="px-5 py-3 bg-slate-50 border-t border-slate-100 flex items-center justify-end">
          <button
            type="button"
            onClick={onClose}
            className="px-3.5 py-1.5 rounded-lg text-xs font-medium text-slate-600 hover:bg-slate-200/60 transition-colors"
          >
            Close
          </button>
        </div>
      </div>
    </div>
  );
}
