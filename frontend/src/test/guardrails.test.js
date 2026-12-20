import crypto from "node:crypto";
import { describe, expect, it } from "vitest";
import { DemoGuardrails, mintDemoJwt } from "../../server.mjs";

describe("Public Demo Guardrails & JWT Minting", () => {
  it("allows only whitelisted demo users and returns their server-side groups", () => {
    const g = new DemoGuardrails();
    expect(g.validateDemoUser("employee_42")?.groups).toEqual([
      "group_engineering",
      "group_backend",
    ]);
    expect(g.validateDemoUser("exec_01")?.groups).toEqual([
      "group_engineering",
      "group_backend",
      "group_executives",
    ]);
    expect(g.validateDemoUser("employee_dave")?.groups).toEqual([]);
    expect(g.validateDemoUser("employee_carol")?.groups).toEqual([]);
    expect(g.validateDemoUser("attacker_admin")).toBeNull();
  });

  it("mints a valid short-expiry HS256 JWT for whitelisted demo users", () => {
    const g = new DemoGuardrails();
    const user = g.validateDemoUser("exec_01");
    const secret = "test_demo_jwt_secret_at_least_32_characters_long";
    const token = mintDemoJwt(user, secret, 300, 1700000000);
    const [hdr, pay, sig] = token.split(".");
    const payload = JSON.parse(Buffer.from(pay, "base64url").toString("utf-8"));
    expect(payload.sub).toBe("exec_01");
    expect(payload.groups).toEqual([
      "group_engineering",
      "group_backend",
      "group_executives",
    ]);
    expect(payload.exp - payload.iat).toBe(300);
    const expectedSig = crypto
      .createHmac("sha256", secret)
      .update(`${hdr}.${pay}`)
      .digest("base64url");
    expect(sig).toBe(expectedSig);
  });

  it("enforces per-IP rate limit", () => {
    const g = new DemoGuardrails({ rateLimitPerMin: 2, dailyAskCap: 100 });
    const now = Date.now();
    expect(g.checkRateLimit("1.2.3.4", now).allowed).toBe(true);
    expect(g.checkRateLimit("1.2.3.4", now + 100).allowed).toBe(true);
    expect(g.checkRateLimit("1.2.3.4", now + 200).allowed).toBe(false);
    expect(g.checkRateLimit("5.6.7.8", now + 200).allowed).toBe(true);
  });

  it("enforces daily Gemini /ask cap", () => {
    const g = new DemoGuardrails({ rateLimitPerMin: 20, dailyAskCap: 2 });
    const now = Date.now();
    expect(g.checkDailyAskCap(now).allowed).toBe(true);
    expect(g.checkDailyAskCap(now).allowed).toBe(true);
    expect(g.checkDailyAskCap(now).allowed).toBe(false);
  });
});
