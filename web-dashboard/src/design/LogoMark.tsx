// علامة PSS الرمزية: عداد مربع بنبضة قياس — SVG مسطح محلي، بلا تدرجات.
export function LogoMark({ size = 26, fg = "#FFFFFF", accent = "#2FA79F" }: { size?: number; fg?: string; accent?: string }) {
  return (
    <svg width={size} height={size} viewBox="0 0 26 26" role="img" aria-label="PSS">
      <rect x="1.5" y="1.5" width="23" height="23" rx="3" fill="none" stroke={accent} strokeWidth="2.4" />
      <path d="M6 16.5 L10 16.5 L12.5 9.5 L15 19 L17.5 13 L20 13" fill="none" stroke={fg} strokeWidth="2.2" strokeLinecap="round" strokeLinejoin="round" />
    </svg>
  );
}
