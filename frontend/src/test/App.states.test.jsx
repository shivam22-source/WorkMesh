import { fireEvent, render, screen } from "@testing-library/react";
import { afterEach, beforeEach, describe, expect, it, vi } from "vitest";
import App from "../App";

describe("WorkMesh Frontend UI States & Formatting", () => {
  beforeEach(() => {
    vi.stubGlobal("fetch", vi.fn());
  });

  afterEach(() => {
    vi.unstubAllGlobals();
  });

  it("1. renders GREETING state in English without calling /api/v1/ask", async () => {
    render(<App />);

    expect(
      screen.getByText(/Follow-ups supported within your session; permissions checked on every turn\./i)
    ).toBeInTheDocument();

    const input = screen.getByLabelText("Ask question");
    fireEvent.change(input, { target: { value: "how are u" } });
    fireEvent.submit(input.closest("form"));

    const greetingCard = await screen.findByTestId("state-greeting");
    expect(greetingCard).toBeInTheDocument();
    expect(greetingCard).toHaveTextContent(
      "I answer questions from your authorized company documents and cite every source. Ask about your team, projects, security audits, financials, or engineering docs."
    );
    expect(fetch).not.toHaveBeenCalled();
  });

  it("2. renders INSUFFICIENT_EVIDENCE state in English without mentioning ACL or permissions", async () => {
    fetch.mockResolvedValueOnce({
      ok: true,
      json: async () => ({
        question: "What did Alex send to Bob about Project Phoenix?",
        answer: "I couldn't find information about this in the sources you have access to.",
        citations: [],
        confidence: "LOW",
        status: "INSUFFICIENT_EVIDENCE",
      }),
    });

    render(<App />);

    const input = screen.getByLabelText("Ask question");
    fireEvent.change(input, {
      target: { value: "What did Alex send to Bob about Project Phoenix?" },
    });
    fireEvent.submit(input.closest("form"));

    const insufficientCard = await screen.findByTestId("state-insufficient");
    expect(insufficientCard).toBeInTheDocument();
    expect(insufficientCard).toHaveTextContent(
      "I couldn't find information about this in the sources you have access to."
    );
    expect(insufficientCard.textContent.toLowerCase()).not.toContain("acl");
    expect(insufficientCard.textContent.toLowerCase()).not.toContain("permission");
  });

  it("3. renders ERROR state with Retry button and recovers when retried", async () => {
    fetch
      .mockResolvedValueOnce({
        ok: false,
        status: 503,
        json: async () => ({
          error: { code: "SERVICE_UNAVAILABLE", message: "Backend busy, retry shortly." },
        }),
      })
      .mockResolvedValueOnce({
        ok: true,
        json: async () => ({
          question: "How do I accept an uploaded file in a request?",
          answer: "Use `UploadFile` in your FastAPI path operation [1].",
          citations: [
            {
              sourceType: "DOCS",
              title: "tutorial/request-files.md",
              url: "docs://tutorial/request-files.md",
              snippet: "Define file parameters with UploadFile.",
            },
          ],
          confidence: "MEDIUM",
          status: "ANSWERED",
        }),
      });

    render(<App />);

    const input = screen.getByLabelText("Ask question");
    fireEvent.change(input, {
      target: { value: "How do I accept an uploaded file in a request?" },
    });
    fireEvent.submit(input.closest("form"));

    const errorCard = await screen.findByTestId("state-error");
    expect(errorCard).toBeInTheDocument();
    expect(errorCard).toHaveTextContent("Backend busy, retry shortly.");

    const retryBtn = screen.getByRole("button", { name: /retry/i });
    fireEvent.click(retryBtn);

    const answeredCard = await screen.findByTestId("state-answered");
    expect(answeredCard).toBeInTheDocument();
    expect(answeredCard).toHaveTextContent("UploadFile");
  });

  it("4. renders [1, 2], [1][2] chips, hides missing [3, 4] chips, formats markdown, and opens chunk modal on click", async () => {
    fetch.mockResolvedValueOnce({
      ok: true,
      json: async () => ({
        question: "How do I accept an uploaded file in a request?",
        answer:
          "**Important:** Use `UploadFile` [1, 2] or `File()` [1][2]. Ignore missing [3, 4].\n```python\nfrom fastapi import UploadFile\n```",
        citations: [
          {
            sourceType: "DOCS",
            title: "Request Files — UploadFile",
            url: "docs://tutorial/request-files.md",
            snippet: "Chunk 1 snippet text",
          },
          {
            sourceType: "DOCS",
            title: "UploadFile class",
            url: "docs://reference/uploadfile.md",
            snippet: "Chunk 2 snippet text",
          },
        ],
        confidence: "MEDIUM",
        status: "ANSWERED",
      }),
    });

    render(<App />);

    const input = screen.getByLabelText("Ask question");
    fireEvent.change(input, {
      target: { value: "How do I accept an uploaded file in a request?" },
    });
    fireEvent.submit(input.closest("form"));

    const answeredCard = await screen.findByTestId("state-answered");
    expect(answeredCard).toBeInTheDocument();
    expect(screen.getByRole("heading", { name: "Sources (2)" })).toBeInTheDocument();

    // [1] and [2] chips exist, [3] and [4] are hidden because citations length is 2
    const chip1Buttons = screen.getAllByRole("button", { name: "[1]" });
    const chip2Buttons = screen.getAllByRole("button", { name: "[2]" });
    expect(chip1Buttons.length).toBe(2);
    expect(chip2Buttons.length).toBe(2);
    expect(screen.queryByRole("button", { name: "[3]" })).not.toBeInTheDocument();
    expect(screen.queryByRole("button", { name: "[4]" })).not.toBeInTheDocument();

    // Bold & inline code & fenced code rendered
    expect(screen.getByText("Important:").closest("strong")).toBeInTheDocument();
    expect(screen.getByText("UploadFile").tagName).toBe("CODE");
    expect(screen.getByText("from fastapi import UploadFile")).toBeInTheDocument();

    // Clicking [2] opens chunk 2 modal
    fireEvent.click(chip2Buttons[0]);
    expect(await screen.findByRole("button", { name: "Close preview" })).toBeInTheDocument();
  });
});
