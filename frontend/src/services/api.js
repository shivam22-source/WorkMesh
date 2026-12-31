import { getDemoUser } from "../config/demoUsers";

function getBaseUrl() {
  return (import.meta.env.VITE_API_BASE_URL || "").replace(/\/+$/, "");
}

function buildHeaders(userId) {
  const user = getDemoUser(userId);
  const headers = {
    "Content-Type": "application/json",
    "X-User-Id": user.id,
  };
  if (user.groups.length > 0) {
    headers["X-User-Groups"] = user.groups.join(",");
  }
  return headers;
}

async function parseErrorMessage(response) {
  try {
    const data = await response.json();
    if (data?.error?.message) {
      return data.error.message;
    }
    if (data?.detail) {
      return typeof data.detail === "string" ? data.detail : JSON.stringify(data.detail);
    }
  } catch {
    // Ignore non-JSON error body
  }
  return `Request failed with HTTP ${response.status}`;
}

export async function askWorkMesh({ question, userId, sourceTypes = [], chatHistory = [] }) {
  const startedAt = performance.now();
  const payload = { question };
  if (sourceTypes.length > 0) {
    payload.sourceTypes = sourceTypes;
  }
  if (chatHistory.length > 0) {
    payload.chatHistory = chatHistory;
  }

  const response = await fetch(`${getBaseUrl()}/api/v1/ask`, {
    method: "POST",
    headers: buildHeaders(userId),
    body: JSON.stringify(payload),
  });

  const latencyMs = Math.round(performance.now() - startedAt);

  if (!response.ok) {
    const msg = await parseErrorMessage(response);
    const err = new Error(msg);
    err.status = response.status;
    err.latencyMs = latencyMs;
    throw err;
  }

  const data = await response.json();
  return { data, latencyMs };
}

export async function askAgentWorkMesh({ question, userId, sourceTypes = [], maxSteps = 5 }) {
  const startedAt = performance.now();
  const payload = { question, max_steps: maxSteps };
  if (sourceTypes.length > 0) {
    payload.source_types = sourceTypes;
  }

  const response = await fetch(`${getBaseUrl()}/api/v1/agent/ask`, {
    method: "POST",
    headers: buildHeaders(userId),
    body: JSON.stringify(payload),
  });

  const latencyMs = Math.round(performance.now() - startedAt);

  if (!response.ok) {
    const msg = await parseErrorMessage(response);
    const err = new Error(msg);
    err.status = response.status;
    err.latencyMs = latencyMs;
    throw err;
  }

  const data = await response.json();
  return { data, latencyMs };
}

export async function submitFeedback({ userId, question, answer, rating, retrievedDocIds = [] }) {
  const response = await fetch(`${getBaseUrl()}/api/v1/feedback`, {
    method: "POST",
    headers: buildHeaders(userId),
    body: JSON.stringify({ question, answer, rating, retrievedDocIds }),
  });
  return response.ok;
}

export async function searchWorkMesh({ query, userId, sourceTypes = [], limit = 15 }) {
  const startedAt = performance.now();
  const payload = { query, limit };
  if (sourceTypes.length > 0) {
    payload.sourceTypes = sourceTypes;
  }

  const response = await fetch(`${getBaseUrl()}/api/v1/search`, {
    method: "POST",
    headers: buildHeaders(userId),
    body: JSON.stringify(payload),
  });

  const latencyMs = Math.round(performance.now() - startedAt);

  if (!response.ok) {
    const msg = await parseErrorMessage(response);
    const err = new Error(msg);
    err.status = response.status;
    err.latencyMs = latencyMs;
    throw err;
  }

  const data = await response.json();
  return { data, latencyMs };
}
