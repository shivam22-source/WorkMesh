import { Box, Clock, HelpCircle, Plus, Search, Sparkles, X } from "lucide-react";
import { getDemoUser, getExamplePromptsForUser } from "../config/demoUsers";

export function Sidebar({
  page,
  onSwitchPage,
  onNewAsk,
  onRunExample,
  recentSessions = [],
  activeSessionId = null,
  onSelectSession,
  activeUserId,
  mobileOpen,
  onCloseMobile,
}) {
  const activeUser = getDemoUser(activeUserId);
  const userExamples = getExamplePromptsForUser(activeUser.id);

  return (
    <aside
      className={`${
        mobileOpen ? "fixed inset-y-0 left-0 z-40 flex" : "hidden lg:flex"
      } w-56 xl:w-64 shrink-0 bg-slate-50 border-r border-slate-200/80 flex-col justify-between select-none`}
    >
      <div className="p-3.5 space-y-5 overflow-y-auto flex-1">
        {/* Brand Header */}
        <div className="flex items-center justify-between px-1.5 pt-0.5">
          <div className="flex items-center gap-2.5">
            <div className="w-7 h-7 rounded-lg bg-indigo-600 flex items-center justify-center text-white shadow-xs">
              <Box className="w-4 h-4" />
            </div>
            <span className="font-semibold text-[15px] tracking-tight text-slate-900">WorkMesh</span>
          </div>
          <button
            type="button"
            onClick={onCloseMobile}
            aria-label="Close sidebar"
            className="lg:hidden p-1 text-slate-400 hover:text-slate-600"
          >
            <X className="w-4 h-4" />
          </button>
        </div>

        {/* New Question CTA */}
        <button
          type="button"
          onClick={() => {
            onNewAsk();
            onCloseMobile();
          }}
          className="w-full flex items-center justify-center gap-2 px-3 py-2 rounded-lg bg-white border border-slate-200/90 text-[13px] font-medium text-slate-700 hover:bg-slate-100/70 hover:border-slate-300 shadow-2xs transition-all"
        >
          <Plus className="w-4 h-4 text-slate-500" />
          <span>New Question</span>
        </button>

        {/* Primary Navigation */}
        <nav className="space-y-0.5">
          <button
            type="button"
            onClick={() => {
              onSwitchPage("ask");
              onCloseMobile();
            }}
            className={`w-full flex items-center gap-2.5 px-2.5 py-2 rounded-lg text-[13px] font-medium transition-colors ${
              page === "ask"
                ? "bg-indigo-50/90 text-indigo-700"
                : "text-slate-600 hover:bg-slate-200/50 hover:text-slate-900"
            }`}
          >
            <Sparkles className="w-4 h-4" />
            <span>Ask AI</span>
          </button>
          <button
            type="button"
            onClick={() => {
              onSwitchPage("search");
              onCloseMobile();
            }}
            className={`w-full flex items-center gap-2.5 px-2.5 py-2 rounded-lg text-[13px] font-medium transition-colors ${
              page === "search"
                ? "bg-indigo-50/90 text-indigo-700"
                : "text-slate-600 hover:bg-slate-200/50 hover:text-slate-900"
            }`}
          >
            <Search className="w-4 h-4" />
            <span>Search</span>
          </button>
        </nav>

        {/* Role-Specific Example Question Buttons */}
        <div>
          <div className="px-2.5 mb-1.5 text-[11px] font-semibold uppercase tracking-wider text-slate-400">
            Try as {activeUser.name.split(" ")[0]}
          </div>
          <div className="space-y-1">
            {userExamples.map((example) => (
              <button
                key={example.id}
                type="button"
                onClick={() => {
                  onRunExample(example);
                  onCloseMobile();
                }}
                title={example.question}
                className="w-full flex items-center gap-2 px-2.5 py-1.5 rounded-lg text-[12.5px] text-slate-600 hover:bg-slate-200/60 hover:text-slate-900 transition-colors text-left"
              >
                <HelpCircle className="w-3.5 h-3.5 text-indigo-500 shrink-0" />
                <span className="truncate">{example.label}</span>
              </button>
            ))}
          </div>
        </div>

        {/* Per-User Recent Chat Sessions */}
        {recentSessions.length > 0 && (
          <div>
            <div className="px-2.5 mb-1.5 text-[11px] font-semibold uppercase tracking-wider text-slate-400">
              Recent ({activeUserId})
            </div>
            <div className="space-y-1">
              {recentSessions.map((sess) => {
                const isActive = sess.id === activeSessionId;
                return (
                  <button
                    key={sess.id}
                    type="button"
                    onClick={() => {
                      onSelectSession(sess.id);
                      onCloseMobile();
                    }}
                    title={sess.title}
                    className={`w-full flex items-center gap-2 px-2.5 py-1.5 rounded-lg text-[12.5px] transition-colors text-left ${
                      isActive
                        ? "bg-indigo-50 text-indigo-700 font-medium"
                        : "text-slate-600 hover:bg-slate-200/60 hover:text-slate-900"
                    }`}
                  >
                    <Clock className="w-3.5 h-3.5 shrink-0 opacity-70" />
                    <span className="truncate">{sess.title}</span>
                  </button>
                );
              })}
            </div>
          </div>
        )}
      </div>

      {/* Bottom Active Demo User Badge */}
      <div className="border-t border-slate-200/80 p-3 bg-slate-50">
        <div className="flex items-start gap-2.5 px-2 py-1.5 rounded-lg">
          <div
            className={`w-8 h-8 rounded-full font-semibold text-xs flex items-center justify-center shrink-0 border mt-0.5 ${activeUser.avatarClass}`}
          >
            {activeUser.initials}
          </div>
          <div className="min-w-0">
            <div className="text-[13px] font-semibold text-slate-800 truncate">{activeUser.name}</div>
            <div className="text-[11px] text-slate-500 truncate">{activeUser.shortRole}</div>
            <div className="text-[10px] text-slate-400 truncate mt-0.5">
              {activeUser.id} • {activeUser.groups.length} group{activeUser.groups.length === 1 ? "" : "s"}
            </div>
          </div>
        </div>
      </div>
    </aside>
  );
}
