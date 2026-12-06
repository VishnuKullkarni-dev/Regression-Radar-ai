import { cleanup, render, screen } from "@testing-library/react";
import { afterEach, describe, expect, it } from "vitest";
import { MemoryRouter } from "react-router-dom";
import { AppShell } from "./AppShell";

describe("responsive application shell", () => {
  afterEach(() => cleanup());

  it("keeps navigation available on mobile and reserves the desktop sidebar space", () => {
    render(
      <MemoryRouter>
        <AppShell />
      </MemoryRouter>,
    );

    expect(screen.getByRole("navigation", { name: "Main navigation" })).toHaveClass("flex-row", "md:flex-col");
    expect(screen.getByRole("main")).toHaveClass("ml-0", "md:ml-56", "min-w-0");
  });
});
