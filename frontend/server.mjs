import http from "node:http";
import crypto from "node:crypto";
import fs from "node:fs";
import path from "node:path";
import { fileURLToPath } from "node:url";

const __dirname = path.dirname(fileURLToPath(import.meta.url));
const DIST_DIR = path.join(__dirname, "dist");

export const DEMO_USERS = Object.freeze({
  employee_42: {
    userId: "employee_42",
    role: "ENGINEER",
    label: "Engineering (employee_42)",
    groups: ["group_engineering", "group_backend"],
  },
  exec_01: {
    userId: "exec_01",
    role: "EXECUTIVE",
    label: "Executive (exec_01)",
    groups: ["group_engineering", "group_backend", "group_executives"],
  },
  employee_dave: {
    userId: "employee_dave",
    role: "USER",
    label: "Dave (employee_dave)",
    groups: [],
  },
  employee_carol: {
    userId: "employee_carol",
    role: "USER",
    label: "Carol (employee_carol)",
    groups: [],
  },
});

export function mintDemoJwt(demoUser, jwtSecret, ttlSeconds = 300, nowSec = Math.floor(Date.now() / 1000)) {
  if (!jwtSecret || jwtSecret.length < 32) {
    throw new Error("JWT_SECRET (>=32 chars) is required to mint demo JWTs.");
  }
  const encode = (obj) => Buffer.from(JSON.stringify(obj)).toString("base64url");
  const header = encode({ alg: "HS256", typ: "JWT" });
  const payload = encode({
    sub: demoUser.userId,
    role: demoUser.role,
    groups: demoUser.groups,
    iat: nowSec,
    exp: nowSec + ttlSeconds,
  });
  const signingInput = `${header}.${payload}`;
  const sig = crypto.createHmac("sha256", jwtSecret).update(signingInput).digest("base64url");
  return `${signingInput}.${sig}`;
}

const MIME_TYPES = {
  ".html": "text/html; charset=utf-8",
  ".js": "application/javascript; charset=utf-8",
  ".css": "text/css; charset=utf-8",
  ".json": "application/json; charset=utf-8",
  ".svg": "image/svg+xml",
  ".png": "image/png",
  ".ico": "image/x-icon",
};

export class DemoGuardrails {
  constructor({
    rateLimitPerMin = Number(process.env.DEMO_RATE_LIMIT_PER_MIN || 20),
    dailyAskCap = Number(process.env.DEMO_DAILY_ASK_CAP || 200),
  } = {}) {
    this.rateLimitPerMin = rateLimitPerMin;
    this.dailyAskCap = dailyAskCap;
    this.ipHits = new Map();
    this.dailyAskCounts = new Map();
  }

  _todayKey(nowMs = Date.now()) {
    return new Date(nowMs).toISOString().slice(0, 10);
  }

  checkRateLimit(ip, nowMs = Date.now()) {
    const windowStart = nowMs - 60_000;
    const hits = (this.ipHits.get(ip) || []).filter((ts) => ts > windowStart);
    if (hits.length >= this.rateLimitPerMin) {
      const retryAfterSec = Math.max(1, Math.ceil((hits[0] + 60_000 - nowMs) / 1000));
      return { allowed: false, retryAfterSec };
    }
    hits.push(nowMs);
    this.ipHits.set(ip, hits);
    return { allowed: true, remaining: this.rateLimitPerMin - hits.length };
  }

  checkDailyAskCap(nowMs = Date.now()) {
    const day = this._todayKey(nowMs);
    const used = this.dailyAskCounts.get(day) || 0;
    if (used >= this.dailyAskCap) {
      return { allowed: false, used, cap: this.dailyAskCap };
    }
    this.dailyAskCounts.set(day, used + 1);
    return { allowed: true, used: used + 1, cap: this.dailyAskCap };
  }

  validateDemoUser(userId) {
    if (!userId || !Object.prototype.hasOwnProperty.call(DEMO_USERS, userId)) {
      return null;
    }
    return DEMO_USERS[userId];
  }
}

function sendJson(res, statusCode, payload, extraHeaders = {}) {
  const body = JSON.stringify(payload);
  res.writeHead(statusCode, {
    "Content-Type": "application/json; charset=utf-8",
    "Content-Length": Buffer.byteLength(body),
    ...extraHeaders,
  });
  res.end(body);
}

function getClientIp(req) {
  const xff = req.headers["x-forwarded-for"];
  if (typeof xff === "string" && xff.trim()) {
    return xff.split(",")[0].trim();
  }
  return req.socket?.remoteAddress || "unknown";
}

function readRequestBody(req) {
  return new Promise((resolve, reject) => {
    const chunks = [];
    let total = 0;
    req.on("data", (chunk) => {
      total += chunk.length;
      if (total > 64 * 1024) {
        reject(new Error("Payload too large"));
        req.destroy();
        return;
      }
      chunks.push(chunk);
    });
    req.on("end", () => resolve(Buffer.concat(chunks)));
    req.on("error", reject);
  });
}

export function createDemoServer({
  backendUrl = process.env.BACKEND_URL || "http://127.0.0.1:8000",
  guardrails = new DemoGuardrails(),
} = {}) {
  return http.createServer(async (req, res) => {
    const urlPath = (req.url || "/").split("?")[0];

    if (urlPath.startsWith("/api/v1/")) {
      if (req.method === "OPTIONS") {
        res.writeHead(204, {
          "Access-Control-Allow-Origin": "*",
          "Access-Control-Allow-Methods": "GET, POST, OPTIONS",
          "Access-Control-Allow-Headers": "Content-Type, X-User-Id",
        });
        res.end();
        return;
      }

      const clientIp = getClientIp(req);
      const rl = guardrails.checkRateLimit(clientIp);
      if (!rl.allowed) {
        sendJson(
          res,
          429,
          {
            error: {
              code: "RATE_LIMITED",
              message: `Too many demo requests. Please retry in ${rl.retryAfterSec}s.`,
            },
          },
          { "Retry-After": String(rl.retryAfterSec) }
        );
        return;
      }

      const requestedUser = String(req.headers["x-user-id"] || "").trim();
      const demoUser = guardrails.validateDemoUser(requestedUser);
      if (!demoUser) {
        sendJson(res, 403, {
          error: {
            code: "DEMO_USER_NOT_ALLOWED",
            message: "Selected user is not in the public demo whitelist.",
          },
        });
        return;
      }

      if (urlPath === "/api/v1/ask" && req.method === "POST") {
        const cap = guardrails.checkDailyAskCap();
        if (!cap.allowed) {
          sendJson(res, 429, {
            error: {
              code: "DAILY_CAP_REACHED",
              message: "Daily public demo Gemini question cap reached. Please try again tomorrow.",
            },
          });
          return;
        }
      }

      try {
        const jwtSecret = process.env.JWT_SECRET || "";
        const token = mintDemoJwt(demoUser, jwtSecret, Number(process.env.DEMO_JWT_TTL_SECONDS || 300));
        const body = req.method === "POST" || req.method === "PUT" ? await readRequestBody(req) : undefined;
        const target = new URL(req.url, backendUrl);
        const upstreamRes = await fetch(target, {
          method: req.method,
          headers: {
            "Content-Type": req.headers["content-type"] || "application/json",
            Authorization: `Bearer ${token}`,
          },
          body,
        });
        const upstreamBody = Buffer.from(await upstreamRes.arrayBuffer());
        res.writeHead(upstreamRes.status, {
          "Content-Type": upstreamRes.headers.get("content-type") || "application/json",
        });
        res.end(upstreamBody);
      } catch (err) {
        sendJson(res, 502, {
          error: {
            code: "UPSTREAM_UNAVAILABLE",
            message: "WorkMesh backend is currently unreachable.",
          },
        });
      }
      return;
    }

    // Serve static files from dist/
    const safePath = urlPath === "/" ? "/index.html" : urlPath;
    const filePath = path.join(DIST_DIR, path.normalize(safePath));
    if (filePath.startsWith(DIST_DIR) && fs.existsSync(filePath) && fs.statSync(filePath).isFile()) {
      const ext = path.extname(filePath);
      res.writeHead(200, { "Content-Type": MIME_TYPES[ext] || "application/octet-stream" });
      fs.createReadStream(filePath).pipe(res);
      return;
    }

    const indexPath = path.join(DIST_DIR, "index.html");
    if (fs.existsSync(indexPath)) {
      res.writeHead(200, { "Content-Type": "text/html; charset=utf-8" });
      fs.createReadStream(indexPath).pipe(res);
      return;
    }

    sendJson(res, 404, { error: { code: "NOT_FOUND", message: "Build frontend first with npm run build." } });
  });
}

if (process.argv[1] && path.resolve(process.argv[1]) === fileURLToPath(import.meta.url)) {
  const port = Number(process.env.DEMO_PORT || 8787);
  const server = createDemoServer();
  server.listen(port, "127.0.0.1", () => {
    console.log(`WorkMesh public demo server listening on http://127.0.0.1:${port}`);
  });
}
