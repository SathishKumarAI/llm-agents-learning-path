// @vitest-environment jsdom
/* Tests for ToolCard and ApprovalCard, in a DOM: what the person sees and can click. */
import { cleanup, fireEvent, render, screen } from "@testing-library/react";
import { afterEach, describe, expect, it, vi } from "vitest";
import { ApprovalCard } from "./ApprovalCard";
import { ScreenCard } from "./ScreenCard";
import { ToolCard } from "./ToolCard";

afterEach(cleanup);

describe("ToolCard", () => {
  it("is closed by default and shows the state in its title", () => {
    const tool = { kind: "tool" as const, id: "c1", name: "calculator", args: { x: 1 } };
    const { container, rerender } = render(<ToolCard tool={tool} />);
    expect(container.querySelector("details")?.open).toBe(false);
    expect(screen.getByText("running")).toBeTruthy();
    rerender(<ToolCard tool={{ ...tool, result: "boom", error: true }} />);
    expect(screen.getByText("error").className).toContain("text-ctp-red");
  });
});

describe("ApprovalCard", () => {
  const request = { name: "write_file", args: { path: "a.txt" } };
  const card = { kind: "approval" as const, requests: [request] };

  it("sends approve or reject from its buttons", () => {
    const onAnswer = vi.fn();
    render(<ApprovalCard card={card} busy={false} onAnswer={onAnswer} />);
    fireEvent.click(screen.getByRole("button", { name: "Approve" }));
    fireEvent.click(screen.getByRole("button", { name: "Reject" }));
    expect(onAnswer.mock.calls).toEqual([["approve"], ["reject"]]);
  });

  it("has no buttons after an answer, so a second resume cannot be sent", () => {
    render(<ApprovalCard card={{ ...card, answer: "approve" }} busy={false} onAnswer={vi.fn()} />);
    expect(screen.queryByRole("button")).toBeNull();
    expect(screen.getByText("Approved.")).toBeTruthy();
  });
});

describe("lesson 36 cards", () => {
  it("shows the sources of a search_files result without opening the card", () => {
    const result = "[1] Bring 3.\n(source: notes.md > Packing)";
    const tool = { kind: "tool" as const, id: "s1", name: "search_files", args: { query: "cookies" } };
    render(<ToolCard tool={{ ...tool, result, error: false }} />);
    expect(screen.getByRole("list", { name: "Sources" }).textContent).toBe("notes.md > Packing");
    expect(screen.getByText("cookies")).toBeTruthy(); // the query shows in the closed title
  });

  it("shows the newest frame of the live view with its URL", () => {
    const shot = { kind: "screen" as const, url: "http://site/a", data: "AAAA", frames: 3 };
    render(<ScreenCard screen={shot} />);
    const img = screen.getByRole("img") as HTMLImageElement;
    expect(img.src).toBe("data:image/jpeg;base64,AAAA");
    expect(img.alt).toContain("http://site/a");
    expect(screen.getByText("frame 3")).toBeTruthy();
  });
});

describe("ApprovalCard question", () => {
  it("shows the first line of the policy's question, not only a ref", () => {
    const request = { name: "browser_click", args: { ref: "e5" }, description: "Click 'Buy now'?\nmore" };
    render(<ApprovalCard card={{ kind: "approval", requests: [request] }} busy={false} onAnswer={vi.fn()} />);
    expect(screen.getByText("Click 'Buy now'?")).toBeTruthy();
    expect(screen.queryByText(/more/)).toBeNull();
  });
});
