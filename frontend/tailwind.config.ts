import type { Config } from "tailwindcss";
const config: Config = {
  content: ["./src/**/*.{ts,tsx}"],
  theme: { extend: {
    colors: {
      ink: "var(--cg-canvas)", midnight: "var(--cg-card)", deepblue: "var(--cg-card)",
      cyanx: "var(--cg-inbound)", violetx: "var(--cg-muted)",
      canvas: "var(--cg-canvas)", card: "var(--cg-card)", hover: "var(--cg-hover)",
      borderx: "var(--cg-border)", textx: "var(--cg-text)", mutedx: "var(--cg-muted)",
    },
    fontFamily: {
      sans: ["var(--font-inter)", "Inter", "ui-sans-system", "system-ui", "sans-serif"],
      mono: ["var(--font-mono)", "JetBrains Mono", "Fira Code", "monospace"],
    },
    boxShadow: { glow: "none", panel: "0 1px 2px rgba(0,0,0,0.18)" },
  } },
  plugins: [],
};
export default config;
