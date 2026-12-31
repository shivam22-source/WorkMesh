import { Menu, PanelRight, ShieldCheck } from "lucide-react";
import { useState } from "react";
import { AskView } from "./components/AskView";
import { PreviewModal } from "./components/PreviewModal";
import { SearchView } from "./components/SearchView";
import { Sidebar } from "./components/Sidebar";
import { SourcesDrawer } from "./components/SourcesDrawer";
import { DEMO_USERS } from "./config/demoUsers";
import { askAgentWorkMesh, askWorkMesh, searchWorkMesh, submitFeedback } from "./services/api";
import { isGreetingQuery } from "./utils/greeting";

const INITIAL_SEARCH_STATE = {
  phase: "idle", // idle | loading | done | error
  results: [],
  latencyMs: 0,
  errorMessage: "",
};

let nextSeq = 1;
const IS_DEMO_MODE = String(import.meta.env.VITE_DEMO_MODE ?? "true").toLowerCase() !== "false";

function getInitialUserId() {
  try {
    const params = new URLSearchParams(window.location.search);
    const fromUrl = params.get("as");
    if (fromUrl && DEMO_USERS.some((u) => u.id === fromUrl)) {
      window.sessionStorage.setItem("workmesh_active_user", fromUrl);
      return fromUrl;
    }
    const fromSession = window.sessionStorage.getItem("workmesh_active_user");
    if (fromSession && DEMO_USERS.some((u) => u.id === fromSession)) {
      return fromSession;
    }
  } catch {
    // Ignore storage access errors in restricted environments
  }
  return DEMO_USERS[0].id;
}

export default function App() {
  const [page, setPage] = useState("ask"); // ask | search
  const [activeUserId, setActiveUserId] = useState(getInitialUserId);
  const [mobileSidebarOpen, setMobileSidebarOpen] = useState(false);

  // Per-user chat sessions: { [userId]: [{ id, title, turns }] }
  const [askInput, setAskInput] = useState("");
  const [askSourceFilters, setAskSourceFilters] = useState([]);
  const [agentMode, setAgentMode] = useState(false);
  const [sessionsByUser, setSessionsByUser] = useState({});
  const [activeSessionIdByUser, setActiveSessionIdByUser] = useState({});
  const [focusedTurnId, setFocusedTurnId] = useState(null);
  const [sourcesDrawerOpen, setSourcesDrawerOpen] = useState(true);
  const [activeCitationIndex, setActiveCitationIndex] = useState(null);

  // Search state
  const [searchQuery, setSearchQuery] = useState("");
  const [searchTab, setSearchTab] = useState("ALL");
  const [searchState, setSearchState] = useState(INITIAL_SEARCH_STATE);

  // Preview modal
  const [previewItem, setPreviewItem] = useState(null);

  const userSessions = sessionsByUser[activeUserId] || [];
  const activeSessionId = activeSessionIdByUser[activeUserId] || null;
  const activeSession = userSessions.find((s) => s.id === activeSessionId) || null;
  const turns = activeSession ? activeSession.turns : [];

  const activeTurn =
    turns.find((t) => t.id === focusedTurnId) || turns[turns.length - 1] || null;
  const drawerCitations = activeTurn?.citations || [];

  const updateTurnInSession = (targetUserId, targetSessionId, turnId, patch) => {
    setSessionsByUser((prev) => ({
      ...prev,
      [targetUserId]: (prev[targetUserId] || []).map((sess) =>
        sess.id === targetSessionId
          ? {
              ...sess,
              turns: sess.turns.map((t) => (t.id === turnId ? { ...t, ...patch } : t)),
            }
          : sess
      ),
    }));
  };

  const runAsk = async (
    rawQuestion,
    overrideUserId = activeUserId,
    replaceTurnId = null,
    forceNewSession = false
  ) => {
    const question = String(rawQuestion || "").trim();
    if (!question) return;

    setPage("ask");
    setAskInput("");
    setActiveCitationIndex(null);

    const existingSessions = sessionsByUser[overrideUserId] || [];
    const currentSessId = forceNewSession ? null : activeSessionIdByUser[overrideUserId] || null;
    const hasCurrentSess = Boolean(
      currentSessId && existingSessions.some((s) => s.id === currentSessId)
    );
    const activeSessObj = hasCurrentSess
      ? existingSessions.find((s) => s.id === currentSessId)
      : null;
    const chatHistory =
      !forceNewSession && activeSessObj
        ? activeSessObj.turns
            .filter((t) => t.id !== replaceTurnId && t.userId === overrideUserId && t.phase !== "loading")
            .slice(-6)
            .map((t) => ({ role: "user", content: t.question }))
        : [];

    const sessionId = hasCurrentSess ? currentSessId : `sess-${nextSeq++}`;
    const turnId = replaceTurnId || `turn-${nextSeq++}`;
    setActiveSessionIdByUser((prev) => ({ ...prev, [overrideUserId]: sessionId }));
    setFocusedTurnId(turnId);

    const initialTurn = {
      id: turnId,
      phase: isGreetingQuery(question) ? "greeting" : "loading",
      question,
      userId: overrideUserId,
      answer: "",
      citations: [],
      warnings: [],
      confidence: "",
      latencyMs: 0,
      errorMessage: "",
    };

    if (replaceTurnId && hasCurrentSess) {
      updateTurnInSession(overrideUserId, sessionId, turnId, initialTurn);
    } else if (hasCurrentSess) {
      setSessionsByUser((prev) => ({
        ...prev,
        [overrideUserId]: (prev[overrideUserId] || []).map((sess) =>
          sess.id === sessionId ? { ...sess, turns: [...sess.turns, initialTurn] } : sess
        ),
      }));
    } else {
      const newSess = { id: sessionId, title: question, turns: [initialTurn] };
      setSessionsByUser((prev) => ({
        ...prev,
        [overrideUserId]: [newSess, ...(prev[overrideUserId] || [])].slice(0, 15),
      }));
    }

    if (initialTurn.phase === "greeting") {
      return;
    }

    try {
      const { data, latencyMs } = agentMode
        ? await askAgentWorkMesh({
            question,
            userId: overrideUserId,
            sourceTypes: askSourceFilters,
          })
        : await askWorkMesh({
            question,
            userId: overrideUserId,
            sourceTypes: askSourceFilters,
            chatHistory,
          });

      const status = String(data.status || "").toUpperCase();
      const trace = Array.isArray(data.trace) ? data.trace : [];
      const plannerMode = data.planner_mode || data.plannerMode || "";
      const stepsTaken = data.steps_taken ?? data.stepsTaken ?? trace.length;
      const tokensUsed = data.tokens_used ?? data.tokensUsed ?? null;
      const citations = Array.isArray(data.citations)
        ? data.citations.map((c) => ({
            ...c,
            sourceType: c.sourceType || c.source_type,
            documentId: c.documentId || c.document_id,
            chunkId: c.chunkId || c.chunk_id,
          }))
        : [];

      if (status === "ANSWERED" || (status === "BUDGET_EXCEEDED" && citations.length > 0)) {
        updateTurnInSession(overrideUserId, sessionId, turnId, {
          phase: "answered",
          question: data.question || question,
          answer: data.answer || "",
          citations,
          warnings: Array.isArray(data.warnings) ? data.warnings : [],
          retrievedDocIds: Array.isArray(data.retrievedDocIds) ? data.retrievedDocIds : [],
          usage: data.usage || (tokensUsed != null ? { total_tokens: tokensUsed } : null),
          feedback: null,
          confidence: data.confidence || "",
          trace,
          plannerMode,
          stepsTaken,
          agentMode,
          latencyMs,
          errorMessage: "",
        });
        setSourcesDrawerOpen(true);
      } else if (status === "INSUFFICIENT_EVIDENCE" || status === "BUDGET_EXCEEDED") {
        updateTurnInSession(overrideUserId, sessionId, turnId, {
          phase: "insufficient",
          question: data.question || question,
          trace,
          plannerMode,
          stepsTaken,
          agentMode,
          latencyMs,
        });
      } else {
        updateTurnInSession(overrideUserId, sessionId, turnId, {
          phase: "error",
          question: data.question || question,
          latencyMs,
          errorMessage: data.answer || "WorkMesh returned an error status.",
        });
      }
    } catch (err) {
      updateTurnInSession(overrideUserId, sessionId, turnId, {
        phase: "error",
        latencyMs: err.latencyMs || 0,
        errorMessage: err.message || "Failed to reach WorkMesh API.",
      });
    }
  };

  const runSearch = async (rawQuery, tabKey = searchTab, overrideUserId = activeUserId) => {
    const query = String(rawQuery || "").trim();
    if (!query) return;

    setSearchState({ ...INITIAL_SEARCH_STATE, phase: "loading" });
    const sourceTypes = tabKey === "ALL" ? [] : [tabKey];

    try {
      const { data, latencyMs } = await searchWorkMesh({
        query,
        userId: overrideUserId,
        sourceTypes,
      });
      setSearchState({
        phase: "done",
        results: Array.isArray(data.results) ? data.results : [],
        latencyMs,
        errorMessage: "",
      });
    } catch (err) {
      setSearchState({
        phase: "error",
        results: [],
        latencyMs: err.latencyMs || 0,
        errorMessage: err.message || "Search failed.",
      });
    }
  };

  const handleUserChange = (newUserId) => {
    setActiveUserId(newUserId);
    // Isolate persona per browser tab using sessionStorage + URL ?as= param (never shared localStorage)
    try {
      window.sessionStorage.setItem("workmesh_active_user", newUserId);
      const url = new URL(window.location.href);
      url.searchParams.set("as", newUserId);
      window.history.replaceState({}, "", url.toString());
    } catch {
      // Ignore storage/history errors
    }
    // Spec 3.2: Switching users clears chat history, context, and cached answers
    setSessionsByUser({});
    setActiveSessionIdByUser({});
    setFocusedTurnId(null);
    setActiveCitationIndex(null);
    setPreviewItem(null);
    setAskInput("");
    setSearchState(INITIAL_SEARCH_STATE);
    if (page === "search" && searchQuery.trim()) {
      runSearch(searchQuery, searchTab, newUserId);
    }
  };

  const handleFeedback = async (turn, rating) => {
    const sessId = activeSessionIdByUser[turn.userId];
    if (sessId) {
      updateTurnInSession(turn.userId, sessId, turn.id, { feedback: rating });
    }
    try {
      await submitFeedback({
        userId: turn.userId,
        question: turn.question,
        answer: turn.answer,
        rating,
        retrievedDocIds: turn.retrievedDocIds || [],
      });
    } catch {
      // Non-blocking feedback logging
    }
  };

  const handleRunExample = (example) => {
    setActiveUserId(example.userId);
    runAsk(example.question, example.userId, null, true);
  };

  const handleAskAsUser = (question, targetUserId) => {
    setActiveUserId(targetUserId);
    runAsk(question, targetUserId, null, true);
  };

  const handleToggleAskSource = (sourceKey) => {
    setAskSourceFilters((prev) =>
      prev.includes(sourceKey) ? prev.filter((item) => item !== sourceKey) : [...prev, sourceKey]
    );
  };

  return (
    <div className="h-screen w-full flex overflow-hidden bg-white text-slate-900">
      {/* Mobile Sidebar Backdrop */}
      {mobileSidebarOpen && (
        <div
          className="fixed inset-0 z-30 bg-slate-900/30 lg:hidden"
          onClick={() => setMobileSidebarOpen(false)}
        />
      )}

      {/* Left Sidebar */}
      <Sidebar
        page={page}
        onSwitchPage={setPage}
        onNewAsk={() => {
          setPage("ask");
          setAskInput("");
          setActiveSessionIdByUser((prev) => ({ ...prev, [activeUserId]: null }));
          setFocusedTurnId(null);
          setActiveCitationIndex(null);
        }}
        onRunExample={handleRunExample}
        recentSessions={userSessions}
        activeSessionId={activeSessionId}
        onSelectSession={(sessId) => {
          setPage("ask");
          setActiveSessionIdByUser((prev) => ({ ...prev, [activeUserId]: sessId }));
          setFocusedTurnId(null);
          setActiveCitationIndex(null);
        }}
        activeUserId={activeUserId}
        mobileOpen={mobileSidebarOpen}
        onCloseMobile={() => setMobileSidebarOpen(false)}
      />

      {/* Main Content */}
      <div className="flex-1 flex flex-col min-w-0 h-screen overflow-hidden bg-white">
        {/* Top Bar */}
        <header className="h-14 border-b border-slate-200/80 px-4 sm:px-6 flex items-center justify-between gap-3 bg-white shrink-0 z-20">
          <div className="flex items-center gap-3 min-w-0">
            <button
              type="button"
              onClick={() => setMobileSidebarOpen(true)}
              aria-label="Open menu"
              className="lg:hidden p-1.5 -ml-1.5 text-slate-500 hover:text-slate-800 hover:bg-slate-100 rounded-lg"
            >
              <Menu className="w-5 h-5" />
            </button>

            <div className="inline-flex items-center bg-slate-100/90 p-0.5 rounded-lg border border-slate-200/70">
              <button
                type="button"
                onClick={() => setPage("search")}
                className={`px-3 py-1 rounded-md text-xs sm:text-[13px] font-medium transition-all ${
                  page === "search"
                    ? "bg-white text-slate-900 shadow-2xs"
                    : "text-slate-500 hover:text-slate-800"
                }`}
              >
                Search
              </button>
              <button
                type="button"
                onClick={() => setPage("ask")}
                className={`px-3 py-1 rounded-md text-xs sm:text-[13px] font-medium transition-all ${
                  page === "ask"
                    ? "bg-white text-slate-900 shadow-2xs"
                    : "text-slate-500 hover:text-slate-800"
                }`}
              >
                Ask AI
              </button>
            </div>
          </div>

          <div className="flex items-center gap-2.5">
            {/* Demo User Switcher (gated behind VITE_DEMO_MODE flag) */}
            {IS_DEMO_MODE && (
              <div className="flex items-center gap-2 bg-white hover:bg-slate-50 border border-slate-200/90 rounded-lg px-2.5 py-1.5 shadow-2xs transition-colors">
                <ShieldCheck className="w-4 h-4 text-emerald-600 shrink-0" />
                <span className="hidden md:inline text-xs text-slate-500 font-medium">
                  Viewing as:
                </span>
                <select
                  aria-label="Viewing User"
                  value={activeUserId}
                  onChange={(e) => handleUserChange(e.target.value)}
                  className="bg-transparent text-xs sm:text-[13px] font-semibold text-slate-800 focus:outline-none cursor-pointer pr-1"
                >
                  {DEMO_USERS.map((u) => (
                    <option key={u.id} value={u.id}>
                      {u.label}
                    </option>
                  ))}
                </select>
              </div>
            )}

            {/* Sources Drawer Toggle */}
            {page === "ask" && (
              <button
                type="button"
                onClick={() => setSourcesDrawerOpen((prev) => !prev)}
                className="hidden sm:flex items-center gap-1.5 px-2.5 py-1.5 rounded-lg border border-slate-200 text-xs font-medium text-slate-600 hover:bg-slate-50 hover:text-slate-900 transition-colors"
              >
                <PanelRight className="w-4 h-4" />
                <span>Sources ({drawerCitations.length})</span>
              </button>
            )}
          </div>
        </header>

        {/* Active Page */}
        {page === "ask" ? (
          <main className="flex-1 flex min-h-0 overflow-hidden">
            <AskView
              activeUserId={activeUserId}
              turns={turns}
              inputValue={askInput}
              onInputChange={setAskInput}
              selectedSources={askSourceFilters}
              onToggleSource={handleToggleAskSource}
              agentMode={agentMode}
              onToggleAgentMode={() => setAgentMode((prev) => !prev)}
              onSubmitQuestion={(q) => runAsk(q)}
              onRetryTurn={(turn) => runAsk(turn.question, turn.userId, turn.id)}
              onAskAsUser={handleAskAsUser}
              onRunExample={handleRunExample}
              onCitationClick={(turnId, citNum) => {
                setFocusedTurnId(turnId);
                setActiveCitationIndex(citNum);
                setSourcesDrawerOpen(true);
                const clickedTurn = turns.find((t) => t.id === turnId);
                const targetCit = clickedTurn?.citations?.[citNum - 1];
                if (targetCit) {
                  setPreviewItem(targetCit);
                }
              }}
              onToggleSourcesDrawer={(turnId) => {
                if (turnId && turnId !== focusedTurnId) {
                  setFocusedTurnId(turnId);
                  setSourcesDrawerOpen(true);
                } else {
                  setSourcesDrawerOpen((prev) => !prev);
                }
              }}
              onFeedback={handleFeedback}
            />
            <SourcesDrawer
              isOpen={sourcesDrawerOpen}
              onClose={() => setSourcesDrawerOpen(false)}
              citations={drawerCitations}
              activeCitationIndex={activeCitationIndex}
              onSelectCitation={setActiveCitationIndex}
              onPreviewCitation={(cit) => setPreviewItem(cit)}
              activeUserId={activeTurn?.userId || activeUserId}
            />
          </main>
        ) : (
          <SearchView
            activeUserId={activeUserId}
            query={searchQuery}
            onQueryChange={setSearchQuery}
            activeTab={searchTab}
            onTabChange={(tab) => {
              setSearchTab(tab);
              if (searchQuery.trim()) {
                runSearch(searchQuery, tab);
              }
            }}
            searchState={searchState}
            onSearchSubmit={(q, tab) => runSearch(q, tab)}
            onPreviewResult={(item) => setPreviewItem(item)}
            onAskFromResult={(title) => runAsk(`Explain ${title}`, activeUserId, null, true)}
          />
        )}
      </div>

      {/* Chunk Preview Modal */}
      <PreviewModal item={previewItem} onClose={() => setPreviewItem(null)} />
    </div>
  );
}
