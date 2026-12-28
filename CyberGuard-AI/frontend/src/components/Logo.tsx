export default function Logo({ size = 40, showText = true, tone = "auto" }: {
  size?: number; showText?: boolean; tone?: "dark" | "light" | "auto";
}) {
  const word = tone === "light" ? "text-[#0A1F33]" : tone === "dark" ? "text-white" : "text-[var(--cg-text)]";
  const sub = tone === "auto" ? "text-[var(--cg-muted)]" : "text-slate-500";
  return (
    <span className="inline-flex items-center gap-3" aria-label="CyberGuard AI">
      <svg width={size} height={size} viewBox="0 0 64 64" role="img" aria-hidden="true" className="shrink-0">
        <path d="M32 3 L55 11 V30 C55 45 45 55 32 61 C19 55 9 45 9 30 V11 Z" fill="#0A2E3F" stroke="#0E7C86" strokeWidth="2.5" />
        <path d="M16 32 C22 23 42 23 48 32 C42 41 22 41 16 32 Z" fill="none" stroke="#7FD1D9" strokeWidth="2" />
        <circle cx="32" cy="32" r="6.5" fill="none" stroke="#7FD1D9" strokeWidth="2" />
        <circle cx="32" cy="32" r="2.6" fill="#FFFFFF" />
      </svg>
      {showText && (
        <span className="leading-tight">
          <span className={`block whitespace-nowrap text-[13px] font-bold tracking-[0.1em] sm:text-[15px] sm:tracking-[0.14em] ${word}`}>
            CYBERGUARD <span className="text-[#0E7C86]">AI</span>
          </span>
          <span className={`block whitespace-nowrap text-[9px] tracking-wide sm:text-[10px] ${sub}`}>Network Threat Detection Platform</span>
        </span>
      )}
    </span>
  );
}
