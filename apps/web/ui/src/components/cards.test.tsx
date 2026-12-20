// @vitest-environment jsdom
/* Tests for ToolCard and ApprovalCard, in a DOM: what the person sees and can click. */
import { cleanup, fireEvent, render, screen } from "@testing-library/react";
import { afterEach, describe, expect, it, vi } from "vitest";
import { ApprovalCard } from "./ApprovalCard";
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
