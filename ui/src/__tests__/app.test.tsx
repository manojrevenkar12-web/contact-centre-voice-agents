import { fireEvent, render, screen, within } from "@testing-library/react";
import { afterEach, describe, expect, it, vi } from "vitest";
import { App } from "../App";
import { eur, pct, toolText } from "../lib/format";
import fixture from "./fixture.json";

afterEach(() => vi.restoreAllMocks());
const ok = (body: unknown = fixture) => new Response(JSON.stringify(body));

describe("dashboard", () => {
  it("shows a skeleton, then every section", async () => {
    vi.spyOn(globalThis, "fetch").mockResolvedValue(ok());
    render(<App />);
    expect(screen.getAllByLabelText("Loading results").length).toBeGreaterThan(0);
    for (const h of [/Replay a call/, /Launch next, intent by intent/, /Five ways to run the phone line/, /What each safeguard buys/]) {
      expect(await screen.findByRole("heading", { name: h })).toBeTruthy();
    }
  });

  it("replays the same caller through another design", async () => {
    vi.spyOn(globalThis, "fetch").mockResolvedValue(ok());
    render(<App />);
    const replay = await screen.findByRole("figure", { name: /replayed call/ });
    expect(within(replay).getAllByText("Recogniser heard", { exact: false }).length).toBeGreaterThan(0);
    expect(within(replay).getByText(/Set cash limit to €1,600/)).toBeTruthy();
    fireEvent.click(within(replay).getByRole("button", { name: "Model acts alone" }));
    expect(await within(replay).findByText(/Set cash limit to €1,000/)).toBeTruthy();
    expect(within(replay).getByText(/A wrong money action/)).toBeTruthy();
  });

  it("switches example calls with tabs", async () => {
    vi.spyOn(globalThis, "fetch").mockResolvedValue(ok());
    render(<App />);
    const tab = await screen.findByRole("tab", { name: /impostor/i });
    fireEvent.click(tab);
    expect(tab.getAttribute("aria-selected")).toBe("true");
    expect(await screen.findByText(/No change made. The call went to a person./)).toBeTruthy();
  });

  it("labels every launch decision with words, not only colour", async () => {
    vi.spyOn(globalThis, "fetch").mockResolvedValue(ok());
    render(<App />);
    const table = await screen.findByRole("table", { name: /Decided on dev seeds/ });
    expect(within(table).getAllByText("Launch").length).toBeGreaterThan(0);
    expect(within(table).getAllByText("Fix first").length).toBe(1);
  });

  it("shows an error with a retry, and retries", async () => {
    const spy = vi.spyOn(globalThis, "fetch").mockResolvedValueOnce(new Response("", { status: 404 })).mockResolvedValue(ok());
    render(<App />);
    expect(await screen.findByRole("alert")).toBeTruthy();
    fireEvent.click(screen.getByRole("button", { name: "Try again" }));
    expect(await screen.findByRole("heading", { name: /Replay a call/ })).toBeTruthy();
    expect(spy).toHaveBeenCalledTimes(2);
  });

  it("shows empty states when a run has no calls or plan", async () => {
    vi.spyOn(globalThis, "fetch").mockResolvedValue(ok({ ...fixture, stories: [], launch: [] }));
    render(<App />);
    expect(await screen.findByText("No replayed calls in this run")).toBeTruthy();
    expect(screen.getByText("No launch plan in this run")).toBeTruthy();
  });
});

describe("format", () => {
  it("formats amounts and tools", () => {
    expect(pct(0.575)).toBe("57.5%");
    expect(eur(-1310)).toBe("−€1,310");
    expect(toolText({ tool: "set_card_region", args: { region: "south_america" } })).toBe("Switched card on for South America");
  });
});
