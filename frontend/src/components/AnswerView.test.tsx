import { describe, it, expect } from "vitest";
import { render, screen, within } from "@testing-library/react";
import AnswerView from "@/components/AnswerView";
import type { Answer } from "@/lib/types";

const MEM_ID = "11111111-2222-3333-4444-555555555555";

function makeAnswer(over: Partial<Answer> = {}): Answer {
  return {
    question: "How does connect_timeout handle retries?",
    answer:
      "Relevant team memory:\n\n- Retries capped at 3 — [memory:" +
      MEM_ID +
      "]\n\nThe primary definition [net/client.py:L1-L7] begins.",
    citations: [
      {
        path: "net/client.py",
        start_line: 1,
        end_line: 7,
        status: "verified",
        verified: true,
        symbol: "net/client.py::connect_timeout",
        snippet: "def connect_timeout(client, retries=3): ...",
      },
    ],
    contexts: [],
    memories: [{ id: MEM_ID, title: "Retries capped at 3", anchor: null }],
    verified_ratio: 1,
    grounded: true,
    latency_ms: 12,
    token_usage: 0,
    llm_provider: "local",
    ...over,
  };
}

describe("AnswerView", () => {
  it("renders the code citation token as a chip in the prose", () => {
    render(<AnswerView answer={makeAnswer()} />);
    expect(screen.getAllByText("net/client.py:L1-L7").length).toBeGreaterThan(0);
  });

  it("renders a [memory:id] token as the memory title, never as a code citation", () => {
    render(<AnswerView answer={makeAnswer()} />);
    // The memory title shows up (chip + the dedicated section).
    expect(screen.getAllByText("Retries capped at 3").length).toBeGreaterThan(0);
    // The raw token must not leak into the DOM.
    expect(screen.queryByText(new RegExp(MEM_ID))).toBeNull();
    expect(screen.queryByText(/\[memory:/)).toBeNull();
  });

  it("separates team memory into its own high-trust section", () => {
    render(<AnswerView answer={makeAnswer()} />);
    const heading = screen.getByText(/Team memory used/i);
    expect(heading).toBeInTheDocument();
    expect(screen.getByText(/not file citations/i)).toBeInTheDocument();
  });

  it("shows the verified meter reflecting only code citations", () => {
    render(<AnswerView answer={makeAnswer()} />);
    expect(screen.getByText(/100% of 1 citation verified against source/i)).toBeInTheDocument();
  });

  it("lists each code citation in the Citations section with its status", () => {
    render(<AnswerView answer={makeAnswer()} />);
    const section = screen.getByText("Citations").closest("div") as HTMLElement;
    expect(within(section).getByText("verified")).toBeInTheDocument();
  });

  it("flags an answer with no grounded citations", () => {
    render(
      <AnswerView
        answer={makeAnswer({
          answer: "Nothing relevant was found.",
          citations: [],
          memories: [],
          verified_ratio: 0,
          grounded: false,
        })}
      />,
    );
    expect(screen.getByText(/no grounded citations/i)).toBeInTheDocument();
    expect(screen.queryByText(/Team memory used/i)).toBeNull();
  });
});
