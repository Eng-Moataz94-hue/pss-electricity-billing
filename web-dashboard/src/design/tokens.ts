// PSS Next — visual tokens for the Power Operations workspace.
export const colors = {
  bg: "#F3F6F4",
  surface: "#FFFFFF",
  surfaceSubtle: "#F7FAF8",
  border: "#E3EAE6",
  borderStrong: "#C8D5CE",
  text: "#10251F",
  textSecondary: "#63756E",
  textDisabled: "#9BAAA4",
  brand: "#087F68",
  brandHover: "#066653",
  brandTint: "#E5F4EF",
  mint: "#B9EF75",
  mintSoft: "#EAF8D9",
  sidebar: "#0C1D25",
  sidebarElevated: "#132C35",
  sidebarSelected: "#1C3D42",
  sidebarHover: "#17323A",
  sidebarDivider: "#263F47",
  sidebarMuted: "#80969A",
  sidebarText: "#D4E0DC",
  sidebarActive: "#B9EF75",
  success: "#16845B",
  successTint: "#E7F6EE",
  warning: "#A96913",
  warningText: "#89540C",
  warningTint: "#FFF5E5",
  danger: "#C84B4B",
  dangerTint: "#FCECEC",
  info: "#27728A",
  infoTint: "#EAF4F8",
  chart: "#0B8A70",
  chartSoft: "#DDF3E9",
  ink: "#10251F",
} as const;

export const space = [0, 4, 8, 12, 16, 24, 32, 48, 64] as const;
export const radius = { sm: 8, md: 14, lg: 20, xl: 26 } as const;
export const fontFamily = '"IBM Plex Sans Arabic", "Segoe UI", sans-serif';

export const typeScale = {
  caption: { fontSize: 12, lineHeight: 1.65 },
  body2: { fontSize: 13, lineHeight: 1.75 },
  body1: { fontSize: 14, lineHeight: 1.75 },
  subtitle: { fontSize: 16, lineHeight: 1.5 },
  h3: { fontSize: 20, lineHeight: 1.4 },
  h2: { fontSize: 26, lineHeight: 1.3 },
  metric: { fontSize: 32, lineHeight: 1.15 },
} as const;

export const shadow = {
  none: "none",
  sm: "0 2px 8px rgba(16, 37, 31, 0.04)",
  md: "0 12px 32px rgba(16, 37, 31, 0.08)",
  float: "0 20px 54px rgba(7, 26, 22, 0.16)",
} as const;
