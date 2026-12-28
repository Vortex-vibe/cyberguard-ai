import { render, screen } from "@testing-library/react";
import { describe, expect, it } from "vitest";
import Logo from "./Logo";
import { StatCard } from "./ui";

describe("Logo", () => {
  it("renders brand name and tagline", () => {
    render(<Logo />);
    expect(screen.getByLabelText("CyberGuard AI")).toBeInTheDocument();
    expect(screen.getByText(/Network Threat Detection Platform/)).toBeInTheDocument();
  });

  it("can render icon only", () => {
    render(<Logo showText={false} />);
    expect(screen.queryByText(/Network Threat Detection/)).not.toBeInTheDocument();
  });
});

describe("StatCard", () => {
  it("renders label, value and hint", () => {
    render(<StatCard label="Bot traffic" value="42" hint="Classified malicious" />);
    expect(screen.getByText("Bot traffic")).toBeInTheDocument();
    expect(screen.getByText("42")).toBeInTheDocument();
    expect(screen.getByText("Classified malicious")).toBeInTheDocument();
  });
});
