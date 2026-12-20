import { AlertCircle, ExternalLink, RefreshCw, Search, Sparkles } from "lucide-react";
import { SourceBadge } from "./SourceBadge";

const SEARCH_TABS = [
  { key: "ALL", label: "All Sources" },
  { key: "DOCS", label: "Docs" },
  { key: "GITHUB", label: "GitHub" },
  { key: "SLACK", label: "Slack" },
  { key: "EMAIL", label: "Email" },
];

export function SearchView({
  activeUserId,
  query,
  onQueryChange,
  activeTab,
  onTabChange,
  searchState,
  onSearchSubmit,
  onPreviewResult,
  onAskFromResult,
}) {
  return (
    <main className="flex-1 overflow-y-auto bg-white">
      <div className="max-w-4xl mx-auto px-4 sm:px-8 py-7 space-y-5">
        {/* Search Input Bar */}
        <form
          onSubmit={(e) => {
            e.preventDefault();
            onSearchSubmit(query, activeTab);
          }}
        >
          <div className="flex items-center gap-3 bg-white border border-slate-300 focus-within:border-indigo-500 focus-within:ring-2 focus-within:ring-indigo-100 rounded-xl px-4 py-3 shadow-xs transition-all">
            <Search className="w-5 h-5 text-slate-400 shrink-0" />
            <input
              type="text"
              value={query}
              onChange={(e) => onQueryChange(e.target.value)}
              placeholder="Search across Docs, GitHub, Slack, and Email..."
              aria-label="Search query"
              className="flex-1 text-[15px] text-slate-900 placeholder:text-slate-400 focus:outline-none min-w-0"
            />
            <button
              type="submit"
              className="px-4 py-1.5 bg-indigo-600 hover:bg-indigo-700 text-white text-sm font-medium rounded-lg transition-colors"
            >
              Search
            </button>
          </div>
        </form>

        {/* Source Filter Tabs + Real Latency */}
        <div className="flex flex-col sm:flex-row sm:items-center justify-between gap-3 border-b border-slate-200/80 pb-3">
          <div className="flex items-center gap-1 overflow-x-auto pb-1 sm:pb-0">
            {SEARCH_TABS.map((tab) => {
              const isSelected = activeTab === tab.key;
              return (
                <button
                  key={tab.key}
                  type="button"
                  onClick={() => onTabChange(tab.key)}
                  className={`px-3 py-1.5 rounded-lg text-xs font-medium transition-colors whitespace-nowrap ${
                    isSelected
                      ? "bg-slate-900 text-white"
                      : "text-slate-600 hover:text-slate-900 hover:bg-slate-100"
                  }`}
                >
                  {tab.label}
                </button>
              );
            })}
          </div>

          {searchState.phase === "done" && (
            <div className="text-xs text-slate-500 font-medium shrink-0">
              {searchState.results.length} result{searchState.results.length === 1 ? "" : "s"} in{" "}
              {searchState.latencyMs} ms · {activeUserId}
            </div>
          )}
        </div>

        {/* Loading */}
        {searchState.phase === "loading" && (
          <div className="space-y-3">
            {[1, 2, 3].map((i) => (
              <div
                key={i}
                className="p-4 rounded-xl border border-slate-200/80 space-y-2 animate-pulse"
              >
                <div className="h-4 bg-slate-100 rounded w-1/3" />
                <div className="h-3 bg-slate-100 rounded w-11/12" />
                <div className="h-3 bg-slate-100 rounded w-2/3" />
              </div>
            ))}
          </div>
        )}

        {/* Error */}
        {searchState.phase === "error" && (
          <div className="p-5 rounded-xl bg-rose-50/70 border border-rose-200 flex items-center justify-between gap-3">
            <div className="flex items-center gap-2.5 text-xs text-rose-800">
              <AlertCircle className="w-4 h-4 text-rose-600 shrink-0" />
              <span>{searchState.errorMessage}</span>
            </div>
            <button
              type="button"
              onClick={() => onSearchSubmit(query, activeTab)}
              className="inline-flex items-center gap-1.5 px-3 py-1.5 rounded-lg bg-white border border-rose-300 text-xs font-medium text-rose-800 hover:bg-rose-50"
            >
              <RefreshCw className="w-3.5 h-3.5" />
              <span>Retry</span>
            </button>
          </div>
        )}

        {/* Idle */}
        {searchState.phase === "idle" && (
          <div className="py-12 text-center text-sm text-slate-500">
            Enter a keyword or phrase (e.g. <span className="font-mono text-slate-700">DC-8692</span>,{" "}
            <span className="font-mono text-slate-700">UploadFile</span>,{" "}
            <span className="font-mono text-slate-700">Phoenix</span>) to search indexed documents.
          </div>
        )}

        {/* Empty Results */}
        {searchState.phase === "done" && searchState.results.length === 0 && (
          <div className="p-6 rounded-xl bg-slate-50 border border-slate-200/80 text-center text-sm text-slate-600">
            No matching documents found for your query.
          </div>
        )}

        {/* Results List */}
        {searchState.phase === "done" && searchState.results.length > 0 && (
          <div className="space-y-3">
            {searchState.results.map((item) => {
              const isHttpUrl = /^https?:\/\//i.test(item.sourceUrl || "");
              return (
                <div
                  key={item.chunkId}
                  onClick={() => onPreviewResult(item)}
                  className="p-4 rounded-xl bg-white border border-slate-200/90 hover:border-indigo-300 hover:shadow-xs transition-all cursor-pointer space-y-2 fade-in"
                >
                  <div className="flex items-center justify-between gap-3">
                    <div className="flex items-center gap-2.5 min-w-0">
                      <SourceBadge sourceType={item.sourceType} />
                      <h3 className="text-sm font-semibold text-slate-900 truncate">
                        {item.title}
                      </h3>
                    </div>
                    <div className="flex items-center gap-2 shrink-0">
                      {isHttpUrl && (
                        <a
                          href={item.sourceUrl}
                          target="_blank"
                          rel="noreferrer"
                          onClick={(e) => e.stopPropagation()}
                          className="p-1 text-slate-400 hover:text-indigo-600"
                          title="Open source URL"
                        >
                          <ExternalLink className="w-3.5 h-3.5" />
                        </a>
                      )}
                      <button
                        type="button"
                        onClick={(e) => {
                          e.stopPropagation();
                          onAskFromResult(item.title);
                        }}
                        className="inline-flex items-center gap-1 px-2.5 py-1 rounded-md bg-indigo-50 hover:bg-indigo-100 text-indigo-700 text-xs font-medium transition-colors"
                      >
                        <Sparkles className="w-3 h-3" />
                        <span>Ask AI</span>
                      </button>
                    </div>
                  </div>

                  <p className="text-[13px] text-slate-600 leading-relaxed line-clamp-3 font-mono bg-slate-50/70 rounded-lg p-2.5 border border-slate-100">
                    {item.snippet}
                  </p>

                  <div className="flex items-center gap-3 text-[11px] text-slate-400">
                    <span>Score: {Number(item.score || 0).toFixed(4)}</span>
                    {item.author && <span>Author: {item.author}</span>}
                  </div>
                </div>
              );
            })}
          </div>
        )}
      </div>
    </main>
  );
}
