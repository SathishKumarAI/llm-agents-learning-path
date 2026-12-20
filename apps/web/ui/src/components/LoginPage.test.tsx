// @vitest-environment jsdom
/* Tests for LoginPage, in a DOM: the labels, a login, a new user, and an error the person sees. */
import { cleanup, fireEvent, render, screen, waitFor } from "@testing-library/react";
import { afterEach, beforeEach, describe, expect, it, vi } from "vitest";
import * as api from "../api";
import { endSession, getSession } from "../session";
import { LoginPage } from "./LoginPage";

beforeEach(() => endSession());
afterEach(() => {
  cleanup();
  vi.restoreAllMocks();
});

function fill(name: string, password: string) {
  fireEvent.change(screen.getByLabelText("Name"), { target: { value: name } });
  fireEvent.change(screen.getByLabelText("Password"), { target: { value: password } });
}

describe("LoginPage", () => {
  it("logs in and starts the session", async () => {
    const login = vi.spyOn(api, "login").mockResolvedValue({ token: "abc", name: "ada" });
    render(<LoginPage />);
    fill("ada", "correct horse battery");
    fireEvent.click(screen.getByRole("button", { name: "Log in" }));
    await waitFor(() => expect(getSession()).toEqual({ token: "abc", name: "ada" }));
    expect(login).toHaveBeenCalledWith("ada", "correct horse battery");
  });

  it("makes a new user first in the other mode", async () => {
    const register = vi.spyOn(api, "register").mockResolvedValue();
    vi.spyOn(api, "login").mockResolvedValue({ token: "abc", name: "bob" });
    render(<LoginPage />);
    fireEvent.click(screen.getByRole("button", { name: "No user yet? Make one" }));
    expect(screen.getByLabelText("Password").getAttribute("autocomplete")).toBe("new-password");
    fill("bob", "correct horse battery");
    fireEvent.click(screen.getByRole("button", { name: "Make the user and log in" }));
    await waitFor(() => expect(getSession()?.name).toBe("bob"));
    expect(register).toHaveBeenCalledWith("bob", "correct horse battery");
  });

  it("shows the API's error in an alert and starts no session", async () => {
    vi.spyOn(api, "login").mockRejectedValue(new Error("401: Wrong name or password."));
    render(<LoginPage />);
    fill("ada", "wrong password!");
    fireEvent.click(screen.getByRole("button", { name: "Log in" }));
    expect((await screen.findByRole("alert")).textContent).toBe("401: Wrong name or password.");
    expect(getSession()).toBeNull();
  });

  it("says why the last session ended", () => {
    endSession("Your session ended. Log in again.");
    render(<LoginPage />);
    expect(screen.getByRole("status").textContent).toBe("Your session ended. Log in again.");
  });
});
