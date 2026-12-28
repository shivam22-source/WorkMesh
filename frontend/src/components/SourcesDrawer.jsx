import { ArrowRight, ExternalLink } from "lucide-react";
import { SourceBadge } from "./SourceBadge";

export function SourcesDrawer({
  isOpen,
  onClose,
  citations,
  activeCitationIndex,
  onSelectCitation,
  onPreviewCitation,
  activeUserId,
}) {
  if (!isOpen) return null;

  return (
    <aside className="w-72 xl:w-[340px] border-l border-slate-200/80 bg-slate-50/60 flex flex-col shrink-0 overflow-hidden">
      <div className="px-4 py-3.5 border-b border-slate-200/80 bg-white flex items-center justify-between">
        <div>
          <h2 className="text-sm font-semibold text-slate-900">
            Sources ({citations.length})
          </h2>
          <p className="text-[11px] text-slate-500">Retrieved for {activeUserId}</p>
        </div>
        <button
          type="button"
          onClick={onClose}
          aria-label="Close sources drawer"
          className="p-1.5 rounded-md text-slate-400 hover:text-slate-700 hover:bg-slate-100 transition-colors"
        >
          <ArrowRight className="w-4 h-4" />
        </button>
      </div>

      <div className="flex-1 overflow-y-auto p-3.5 space-y-3">
        {citations.length === 0 ? (
          <div className="text-xs text-slate-400 text-center py-8 px-4">
            Citations from answered questions will appear here.
          </div>
        ) : (
          citations.map((cit, idx) => {
            const citationNumber = idx + 1;
            const isHighlighted = activeCitationIndex === citationNumber;
            const isHttpUrl = /^https?:\/\//i.test(cit.url || "");
            return (
              <div
                key={`${cit.title}-${citationNumber}`}
                onClick={() => {
                  onSelectCitation(citationNumber);
                  onPreviewCitation(cit);
                }}
                className={`p-3 rounded-xl bg-white border transition-all cursor-pointer ${
                  isHighlighted
                    ? "border-indigo-400 ring-2 ring-indigo-100 shadow-xs"
                    : "border-slate-200/80 hover:border-slate-300"
                }`}
              >
                <div className="flex items-center justify-between gap-2 mb-1.5">
                  <div className="flex items-center gap-2 min-w-0">
                    <span className="inline-flex items-center justify-center w-5 h-5 rounded bg-indigo-50 text-indigo-700 font-semibold text-[11px] border border-indigo-200/70 shrink-0">
                      {citationNumber}
                    </span>
                    <SourceBadge sourceType={cit.sourceType} />
                  </div>
                  {isHttpUrl && (
                    <a
                      href={cit.url}
                      target="_blank"
                      rel="noreferrer"
                      onClick={(e) => e.stopPropagation()}
                      className="text-slate-400 hover:text-indigo-600 p-0.5"
                      title="Open source URL"
                    >
                      <ExternalLink className="w-3.5 h-3.5" />
                    </a>
                  )}
                </div>

                <div className="text-[13px] font-semibold text-slate-900 leading-snug mb-1.5 line-clamp-2">
                  {cit.title}
                </div>

                <p className="text-xs text-slate-600 leading-relaxed line-clamp-4 font-mono bg-slate-50/70 rounded-lg p-2 border border-slate-100">
                  {cit.snippet}
                </p>
              </div>
            );
          })
        )}
      </div>
    </aside>
  );
}
