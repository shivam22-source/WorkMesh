import {
  AlertCircle,
  ArrowRight,
  BookOpen,
  Bot,
  Check,
  ChevronDown,
  ChevronRight,
  Copy,
  FileText,
  GitBranch,
  Hash,
  Info,
  Mail,
  MessageSquare,
  RefreshCw,
  Search,
  ShieldCheck,
  Sparkles,
  ThumbsDown,
  ThumbsUp,
  User,
} from "lucide-react";
import { useEffect, useRef, useState } from "react";
import { DEMO_USERS, getDemoUser, getExamplePromptsForUser } from "../config/demoUsers";
import { GREETING_TEXT } from "../utils/greeting";

const SOURCE_FILTER_BUTTONS = [
  { key: "GITHUB", label: "GitHub", Icon: GitBranch },
  { key: "SLACK", label: "Slack", Icon: Hash },
  { key: "EMAIL", label: "Email", Icon: Mail },
  { key: "DOCS", label: "Docs", Icon: FileText },
];

function formatElapsed(ms) {
  const val = Math.round(Number(ms || 0));
  if (val >= 1000) {
    return `${(val / 1000).toFixed(2)}s`;
  }
  return `${val} ms`;
}

function renderInlineTextWithCitations(text, citations, onCitationClick, keyPrefix) {
  const parts = String(text || "").split(/(\[\d+(?:\s*,\s*\d+)*\])/g);
  return parts.map((part, idx) => {
    const match = part.match(/^\[(\d+(?:\s*,\s*\d+)*)\]$/);
    if (match) {
      const nums = match[1]
        .split(",")
        .map((s) => Number(s.trim()))
        .filter((n) => Number.isInteger(n) && n >= 1 && n <= citations.length);
      if (nums.length === 0) {
        return null;
      }
      return (
        <span key={`${keyPrefix}-cgrp-${idx}`} className="inline-flex items-center">
          {nums.map((citNum) => (
            <button
              key={`${keyPrefix}-cit-${idx}-${citNum}`}
              type="button"
              onClick={() => onCitationClick(citNum)}
              className="inline-flex items-center px-1 py-0.25 ml-0.5 rounded bg-indigo-50 text-indigo-700 hover:bg-indigo-100 border border-indigo-200/80 text-xs font-semibold align-baseline transition-colors"
              title={citations[citNum - 1]?.title || `Source ${citNum}`}
            >
              [{citNum}]
            </button>
          ))}
        </span>
      );
    }
    return <span key={`${keyPrefix}-txt-${idx}`}>{part}</span>;
  });
}

function renderBoldAndCitations(text, citations, onCitationClick, keyPrefix) {
  const boldParts = String(text || "").split(/(\*\*[^*\n]+\*\*)/g);
  return boldParts.map((part, idx) => {
    if (part.startsWith("**") && part.endsWith("**") && part.length > 4) {
      return (
        <strong key={`${keyPrefix}-b-${idx}`} className="font-semibold text-slate-900">
          {renderInlineTextWithCitations(
            part.slice(2, -2),
            citations,
            onCitationClick,
            `${keyPrefix}-bi-${idx}`
          )}
        </strong>
      );
    }
    return renderInlineTextWithCitations(
      part,
      citations,
      onCitationClick,
      `${keyPrefix}-p-${idx}`
    );
  });
}

function renderFormattedAnswer(answerText, citations, onCitationClick) {
  const fenceParts = String(answerText || "").split(/(```[\s\S]*?```)/g);
  return fenceParts.map((segment, fIdx) => {
    if (segment.startsWith("```") && segment.endsWith("```") && segment.length >= 6) {
      const inner = segment.slice(3, -3).replace(/^[a-zA-Z0-9_-]+\n/, "");
      return (
        <pre
          key={`fence-${fIdx}`}
          className="my-2.5 p-3.5 rounded-xl bg-slate-900 text-slate-100 text-xs font-mono overflow-x-auto leading-relaxed"
        >
          <code>{inner.trimEnd()}</code>
        </pre>
      );
    }

    const codeParts = segment.split(/(`[^`\n]+`)/g);
    return (
      <span key={`seg-${fIdx}`}>
        {codeParts.map((cp, cIdx) => {
          if (cp.startsWith("`") && cp.endsWith("`") && cp.length > 2) {
            return (
              <code
                key={`code-${fIdx}-${cIdx}`}
                className="px-1.5 py-0.5 rounded bg-slate-100 text-slate-800 font-mono text-[12.5px]"
              >
                {cp.slice(1, -1)}
              </code>
            );
          }
          return renderBoldAndCitations(
            cp,
            citations,
            onCitationClick,
            `seg-${fIdx}-${cIdx}`
          );
        })}
      </span>
    );
  });
}

function AgentStepTracePanel({ trace, plannerMode }) {
  const [open, setOpen] = useState(true);
  if (!Array.isArray(trace) || trace.length === 0) return null;

  const modeLabel = plannerMode === "llm_json" ? "LLM JSON Planner" : "Fallback Router";

  return (
    <div
      data-testid="agent-trace-panel"
      className="rounded-xl border border-indigo-200/80 bg-indigo-50/30 overflow-hidden"
    >
      <button
        type="button"
        onClick={() => setOpen((prev) => !prev)}
        className="w-full px-3.5 py-2 flex items-center justify-between gap-2 text-xs font-medium text-indigo-900 hover:bg-indigo-50/70 transition-colors"
      >
        <div className="flex items-center gap-2 min-w-0">
          {open ? (
            <ChevronDown className="w-3.5 h-3.5 text-indigo-500 shrink-0" />
          ) : (
            <ChevronRight className="w-3.5 h-3.5 text-indigo-500 shrink-0" />
          )}
          <Bot className="w-3.5 h-3.5 text-indigo-600 shrink-0" />
          <span className="truncate">
            Agent Trace · {trace.length} step{trace.length === 1 ? "" : "s"} · {modeLabel}
          </span>
        </div>
        <span className="inline-flex items-center gap-1 px-2 py-0.5 rounded-full bg-emerald-50 text-emerald-700 border border-emerald-200 text-[10px] font-semibold shrink-0">
          <ShieldCheck className="w-3 h-3" />
          SQL ACL
        </span>
      </button>

      {open && (
        <div className="border-t border-indigo-200/60 divide-y divide-indigo-100/80 bg-white/80">
          {trace.map((step) => {
            const searchMode = step.args?.mode;
            const resCount = step.result_count ?? step.resultCount ?? 0;
            const elapsed = step.elapsed_ms ?? step.elapsedMs ?? 0;
            return (
              <div key={`${step.step}-${step.args_hash || step.tool}`} className="px-3.5 py-2 text-xs space-y-1">
                <div className="flex flex-wrap items-center gap-1.5">
                  <span className="px-1.5 py-0.5 rounded bg-slate-100 text-slate-600 font-mono text-[10px] font-semibold">
                    #{step.step}
                  </span>
                  <span className="font-mono font-semibold text-indigo-700">{step.tool}</span>
                  {searchMode && (
                    <span className="px-1.5 py-0.5 rounded-full bg-indigo-50 text-indigo-700 border border-indigo-200/70 text-[10px] font-medium">
                      {searchMode}
                    </span>
                  )}
                  <span className="ml-auto text-[11px] text-slate-400">
                    {resCount} result{resCount === 1 ? "" : "s"} · {formatElapsed(elapsed)}
                  </span>
                </div>
                {step.reason && (
                  <div className="text-[11px] text-slate-500">{step.reason}</div>
                )}
              </div>
            );
          })}
        </div>
      )}
    </div>
  );
}

function TurnItem({
  turn,
  isLast,
  onRetryTurn,
  onAskAsUser,
  onCitationClick,
  onToggleSourcesDrawer,
  onFeedback,
}) {
  const [copied, setCopied] = useState(false);

  const handleCopy = async () => {
    if (!turn.answer) return;
    try {
      await navigator.clipboard.writeText(turn.answer);
      setCopied(true);
      setTimeout(() => setCopied(false), 1500);
    } catch {
      // Ignore clipboard failure
    }
  };

  const otherUsers = DEMO_USERS.filter((u) => u.id !== turn.userId);

  return (
    <div className="space-y-4 pb-6 border-b border-slate-100 last:border-b-0 fade-in">
      {/* User Question Bubble */}
      <div className="flex items-start gap-3 bg-slate-50 border border-slate-200/70 rounded-xl px-4 py-3">
        <div className="w-7 h-7 rounded-full bg-white border border-slate-200 flex items-center justify-center text-slate-500 shrink-0 mt-0.5">
          <User className="w-4 h-4" />
        </div>
        <div className="flex-1 min-w-0">
          <div className="text-[11px] font-medium text-slate-400 mb-0.5">
            Asked by {turn.userId}
          </div>
          <div className="text-[15px] font-medium text-slate-900 leading-snug">
            {turn.question}
          </div>
        </div>
      </div>

      {/* Loading */}
      {turn.phase === "loading" && (
        <div className="space-y-3 py-1" role="status" aria-label="Loading answer">
          <div className="inline-flex items-center gap-2 px-3 py-1 rounded-full bg-indigo-50 border border-indigo-200/70 text-xs font-medium text-indigo-700">
            <span className="w-2 h-2 rounded-full bg-indigo-500 animate-pulse" />
            <span>Searching authorized knowledge &amp; synthesizing...</span>
          </div>
          <div className="space-y-2">
            <div className="h-4 bg-slate-100 rounded w-11/12 animate-pulse" />
            <div className="h-4 bg-slate-100 rounded w-4/5 animate-pulse" />
          </div>
        </div>
      )}

      {/* State 1: GREETING */}
      {turn.phase === "greeting" && (
        <div
          data-testid="state-greeting"
          className="rounded-xl bg-indigo-50/50 border border-indigo-200/70 p-4 space-y-2"
        >
          <div className="flex items-center gap-2 text-xs font-semibold text-indigo-700">
            <MessageSquare className="w-4 h-4" />
            <span>WorkMesh Assistant</span>
          </div>
          <p className="text-[14px] text-slate-800 leading-relaxed">{GREETING_TEXT}</p>
        </div>
      )}

      {/* State 2: ANSWERED */}
      {turn.phase === "answered" && (
        <div data-testid="state-answered" className="space-y-4">
          <div className="flex flex-wrap items-center gap-2">
            <span className="inline-flex items-center gap-1.5 px-3 py-1 rounded-full text-xs font-medium bg-emerald-50 text-emerald-700 border border-emerald-200">
              <Check className="w-3.5 h-3.5" />
              <span>
                Answered · {formatElapsed(turn.latencyMs)} · {turn.citations.length} source
                {turn.citations.length === 1 ? "" : "s"}
              </span>
            </span>
            {turn.confidence && (
              <span className="px-2.5 py-1 rounded-full text-[11px] font-medium bg-slate-100 text-slate-600 border border-slate-200">
                Confidence: {turn.confidence}
              </span>
            )}
          </div>

          <AgentStepTracePanel trace={turn.trace} plannerMode={turn.plannerMode} />

          <div className="text-[14.5px] text-slate-800 leading-relaxed whitespace-pre-wrap">
            {renderFormattedAnswer(turn.answer, turn.citations, (citNum) =>
              onCitationClick(turn.id, citNum)
            )}
          </div>

          {Array.isArray(turn.warnings) && turn.warnings.length > 0 && (
            <div className="flex items-start gap-2 px-3 py-2 rounded-lg bg-amber-50 border border-amber-200/80 text-xs text-amber-800">
              <AlertCircle className="w-3.5 h-3.5 shrink-0 mt-0.5 text-amber-600" />
              <span>{turn.warnings.join(" • ")}</span>
            </div>
          )}

          <div className="flex flex-wrap items-center gap-2 pt-1">
            <button
              type="button"
              onClick={handleCopy}
              className="inline-flex items-center gap-1.5 px-2.5 py-1.5 rounded-lg text-xs font-medium text-slate-500 hover:text-slate-800 hover:bg-slate-100 transition-colors"
            >
              {copied ? <Check className="w-3.5 h-3.5 text-emerald-600" /> : <Copy className="w-3.5 h-3.5" />}
              <span>{copied ? "Copied" : "Copy"}</span>
            </button>
            <button
              type="button"
              onClick={() => onRetryTurn(turn)}
              className="inline-flex items-center gap-1.5 px-2.5 py-1.5 rounded-lg text-xs font-medium text-slate-500 hover:text-slate-800 hover:bg-slate-100 transition-colors"
            >
              <RefreshCw className="w-3.5 h-3.5" />
              <span>Ask Again</span>
            </button>
            <button
              type="button"
              onClick={() => onToggleSourcesDrawer(turn.id)}
              className="inline-flex items-center gap-1.5 px-2.5 py-1.5 rounded-lg text-xs font-medium text-slate-500 hover:text-slate-800 hover:bg-slate-100 transition-colors"
            >
              <BookOpen className="w-3.5 h-3.5" />
              <span>Sources ({turn.citations.length})</span>
            </button>
            <div className="flex items-center gap-1 ml-auto">
              <button
                type="button"
                aria-label="Helpful answer"
                onClick={() => onFeedback?.(turn, "up")}
                className={`p-1.5 rounded-lg transition-colors ${
                  turn.feedback === "up"
                    ? "bg-emerald-50 text-emerald-700"
                    : "text-slate-400 hover:text-emerald-700 hover:bg-emerald-50"
                }`}
                title="Helpful"
              >
                <ThumbsUp className="w-3.5 h-3.5" />
              </button>
              <button
                type="button"
                aria-label="Unhelpful answer"
                onClick={() => onFeedback?.(turn, "down")}
                className={`p-1.5 rounded-lg transition-colors ${
                  turn.feedback === "down"
                    ? "bg-rose-50 text-rose-700"
                    : "text-slate-400 hover:text-rose-700 hover:bg-rose-50"
                }`}
                title="Needs improvement"
              >
                <ThumbsDown className="w-3.5 h-3.5" />
              </button>
            </div>
          </div>
        </div>
      )}

      {/* State 3: INSUFFICIENT_EVIDENCE */}
      {turn.phase === "insufficient" && (
        <div data-testid="state-insufficient" className="space-y-3">
          <div className="inline-flex items-center gap-1.5 px-3 py-1 rounded-full text-xs font-medium bg-amber-50 text-amber-800 border border-amber-200">
            <Info className="w-3.5 h-3.5" />
            <span>No matching evidence · {formatElapsed(turn.latencyMs)}</span>
          </div>
          <div className="p-5 rounded-xl bg-slate-50 border border-slate-200/90 text-[14.5px] font-medium text-slate-800">
            I couldn&apos;t find information about this in the sources you have access to.
          </div>
        </div>
      )}

      {/* State 4: ERROR */}
      {turn.phase === "error" && (
        <div
          data-testid="state-error"
          className="p-5 rounded-xl bg-rose-50/70 border border-rose-200 space-y-3"
        >
          <div className="flex items-start gap-2.5">
            <AlertCircle className="w-5 h-5 text-rose-600 shrink-0 mt-0.5" />
            <div className="space-y-1">
              <div className="text-sm font-semibold text-rose-900">
                Unable to complete request {turn.latencyMs ? `(${formatElapsed(turn.latencyMs)})` : ""}
              </div>
              <p className="text-xs text-rose-800">
                {turn.errorMessage || "An unexpected error occurred while contacting WorkMesh."}
              </p>
            </div>
          </div>
          <div>
            <button
              type="button"
              onClick={() => onRetryTurn(turn)}
              className="inline-flex items-center gap-1.5 px-3 py-1.5 rounded-lg bg-white border border-rose-300 text-xs font-medium text-rose-800 hover:bg-rose-50 transition-colors"
            >
              <RefreshCw className="w-3.5 h-3.5" />
              <span>Retry</span>
            </button>
          </div>
        </div>
      )}

      {/* Ask the same question as <other user> chips */}
      {turn.phase !== "loading" && turn.phase !== "greeting" && (
        <div className="flex flex-wrap items-center gap-1.5 pt-1">
          <span className="text-[11px] text-slate-400 mr-1">Ask the same question as:</span>
          {otherUsers.map((u) => (
            <button
              key={u.id}
              type="button"
              onClick={() => onAskAsUser(turn.question, u.id)}
              className="px-2.5 py-1 rounded-full bg-slate-100 hover:bg-indigo-50 text-slate-700 hover:text-indigo-700 border border-slate-200/80 hover:border-indigo-200 text-[11px] font-medium transition-colors"
            >
              {u.id}
            </button>
          ))}
        </div>
      )}
    </div>
  );
}

export function AskView({
  activeUserId,
  turns,
  inputValue,
  onInputChange,
  selectedSources,
  onToggleSource,
  agentMode = false,
  onToggleAgentMode,
  onSubmitQuestion,
  onRetryTurn,
  onAskAsUser,
  onRunExample,
  onCitationClick,
  onToggleSourcesDrawer,
  onFeedback,
}) {
  const bottomRef = useRef(null);
  const activeUser = getDemoUser(activeUserId);
  const userExamples = getExamplePromptsForUser(activeUser.id);

  useEffect(() => {
    bottomRef.current?.scrollIntoView?.({ behavior: "smooth" });
  }, [turns.length]);

  return (
    <div className="flex-1 flex flex-col min-w-0 h-full overflow-hidden">
      {/* Scrollable Thread Workspace */}
      <div className="flex-1 overflow-y-auto px-4 sm:px-6 xl:px-8 pt-5 pb-6">
        <div className="max-w-3xl mx-auto space-y-5">
          {/* Active Persona Context Banner */}
          <div className="flex flex-wrap items-center justify-between gap-2 px-3.5 py-2 rounded-lg bg-slate-50 border border-slate-200/80 text-xs text-slate-600">
            <div className="flex items-center gap-2 min-w-0">
              <Info className="w-3.5 h-3.5 text-slate-400 shrink-0" />
              <span className="truncate">
                Viewing as <strong className="text-slate-800">{activeUser.name}</strong> ({activeUser.shortRole}) • Follow-ups supported within your session; permissions checked on every turn.
              </span>
            </div>
            <div className="flex items-center gap-2">
              {onToggleAgentMode && (
                <button
                  type="button"
                  onClick={onToggleAgentMode}
                  aria-pressed={agentMode}
                  data-testid="agent-mode-toggle"
                  className={`inline-flex items-center gap-1.5 px-2.5 py-1 rounded-full border text-[11px] font-semibold transition-colors ${
                    agentMode
                      ? "bg-indigo-600 text-white border-indigo-600"
                      : "bg-white text-slate-600 border-slate-200 hover:border-indigo-300 hover:text-indigo-700"
                  }`}
                >
                  <Bot className="w-3 h-3" />
                  <span>{agentMode ? "Agent Mode: ON" : "Agent Mode"}</span>
                </button>
              )}
              <span className="text-[11px] text-slate-400">
                {activeUser.groups.length} access group{activeUser.groups.length === 1 ? "" : "s"}
              </span>
            </div>
          </div>

          {/* Idle State */}
          {turns.length === 0 && (
            <div className="py-8 text-center space-y-6 fade-in">
              <div className="w-11 h-11 rounded-2xl bg-indigo-50 border border-indigo-200/70 text-indigo-600 flex items-center justify-center mx-auto">
                <Sparkles className="w-5 h-5" />
              </div>
              <div className="space-y-1.5 max-w-md mx-auto">
                <h1 className="text-lg font-semibold text-slate-900">Ask WorkMesh</h1>
                <p className="text-sm text-slate-500">
                  Permission-aware enterprise RAG across Org Docs, Exec Briefs, GitHub, Slack, and Email.
                </p>
              </div>
              <div className="space-y-2 max-w-2xl mx-auto">
                <div className="text-[11px] font-semibold uppercase tracking-wider text-slate-400">
                  Suggested for {activeUser.name} ({activeUser.shortRole})
                </div>
                <div className="flex flex-wrap items-center justify-center gap-2">
                  {userExamples.map((example) => (
                    <button
                      key={example.id}
                      type="button"
                      onClick={() => onRunExample(example)}
                      className="px-3 py-1.5 rounded-lg bg-white border border-slate-200 hover:border-indigo-300 hover:bg-indigo-50/40 text-xs font-medium text-slate-700 transition-colors"
                    >
                      {example.label}
                    </button>
                  ))}
                </div>
              </div>
            </div>
          )}

          {/* Thread History */}
          {turns.map((turn, idx) => (
            <TurnItem
              key={turn.id}
              turn={turn}
              isLast={idx === turns.length - 1}
              onRetryTurn={onRetryTurn}
              onAskAsUser={onAskAsUser}
              onCitationClick={onCitationClick}
              onToggleSourcesDrawer={onToggleSourcesDrawer}
              onFeedback={onFeedback}
            />
          ))}
          <div ref={bottomRef} />
        </div>
      </div>

      {/* Fixed Non-Overlapping Footer Input Bar */}
      <div className="shrink-0 border-t border-slate-200/70 bg-white px-4 sm:px-6 xl:px-8 py-3">
        <form
          onSubmit={(e) => {
            e.preventDefault();
            onSubmitQuestion(inputValue);
          }}
          className="max-w-3xl mx-auto"
        >
          <div className="flex items-center gap-2 bg-white border border-slate-300/90 focus-within:border-indigo-500 focus-within:ring-2 focus-within:ring-indigo-100 rounded-xl px-3.5 py-2 shadow-sm transition-all">
            <Search className="w-4 h-4 text-slate-400 shrink-0" />
            <input
              type="text"
              value={inputValue}
              onChange={(e) => onInputChange(e.target.value)}
              placeholder={`Ask as ${activeUser.name} across company knowledge...`}
              aria-label="Ask question"
              className="flex-1 bg-transparent text-sm text-slate-900 placeholder:text-slate-400 focus:outline-none py-1 min-w-0"
            />
            <div className="hidden sm:flex items-center gap-1 border-l border-slate-200 pl-2">
              {SOURCE_FILTER_BUTTONS.map(({ key, label, Icon }) => {
                const active = selectedSources.includes(key);
                return (
                  <button
                    key={key}
                    type="button"
                    onClick={() => onToggleSource(key)}
                    title={`Filter: ${label}`}
                    aria-pressed={active}
                    className={`p-1.5 rounded-md transition-colors ${
                      active
                        ? "bg-indigo-50 text-indigo-700"
                        : "text-slate-400 hover:text-slate-700 hover:bg-slate-100"
                    }`}
                  >
                    <Icon className="w-4 h-4" />
                  </button>
                );
              })}
            </div>
            <button
              type="submit"
              aria-label="Submit question"
              className="w-8 h-8 rounded-lg bg-indigo-600 hover:bg-indigo-700 text-white flex items-center justify-center shrink-0 transition-colors shadow-2xs"
            >
              <ArrowRight className="w-4 h-4" />
            </button>
          </div>
        </form>
      </div>
    </div>
  );
}
