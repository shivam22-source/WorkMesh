const GREETING_PATTERNS = [
  /^(hi|hello|hey|hii+|helo|namaste|hola|yo|sup)$/i,
  /^(good\s+(morning|afternoon|evening|night))$/i,
  /^(thanks|thank\s+you|thx|ty)$/i,
  /^(who\s+are\s+you|what\s+are\s+you|what\s+can\s+you\s+do|help)$/i,
  /^(how\s+are\s+you|how\s+are\s+u)$/i,
];

export function isGreetingQuery(rawInput) {
  const normalized = String(rawInput || "")
    .trim()
    .replace(/[!?.।,]+$/g, "")
    .replace(/\s+/g, " ");

  if (!normalized) {
    return false;
  }

  return GREETING_PATTERNS.some((pattern) => pattern.test(normalized));
}

export const GREETING_TEXT =
  "I answer questions from your authorized company documents and cite every source. Ask about your team, projects, security audits, financials, or engineering docs.";
