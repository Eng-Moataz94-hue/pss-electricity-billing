// PSS Next — unified MUI layer. Components remain RTL and keyboard accessible.
import { createTheme } from "@mui/material";
import { colors, fontFamily, radius, shadow } from "./tokens";

export const theme = createTheme({
  direction: "rtl",
  palette: {
    mode: "light",
    background: { default: colors.bg, paper: colors.surface },
    text: { primary: colors.text, secondary: colors.textSecondary, disabled: colors.textDisabled },
    primary: { main: colors.brand, dark: colors.brandHover, contrastText: "#FFFFFF" },
    success: { main: colors.success },
    warning: { main: colors.warningText },
    error: { main: colors.danger },
    info: { main: colors.info },
    divider: colors.border,
  },
  shape: { borderRadius: radius.md },
  transitions: { duration: { shortest: 120, shorter: 150, short: 160, standard: 210, complex: 260, enteringScreen: 220, leavingScreen: 150 } },
  shadows: [
    "none", shadow.sm, shadow.sm, shadow.sm, shadow.sm, shadow.sm, shadow.sm, shadow.sm,
    shadow.sm, shadow.sm, shadow.sm, shadow.sm, shadow.sm, shadow.sm, shadow.sm, shadow.sm,
    shadow.sm, shadow.sm, shadow.sm, shadow.sm, shadow.sm, shadow.sm, shadow.sm, shadow.sm, shadow.sm,
  ],
  typography: {
    fontFamily,
    fontSize: 14,
    h1: { fontSize: 32, fontWeight: 700, lineHeight: 1.3, letterSpacing: "-0.04em" },
    h2: { fontSize: 26, fontWeight: 700, lineHeight: 1.3, letterSpacing: "-0.03em" },
    h3: { fontSize: 21, fontWeight: 700, lineHeight: 1.4 },
    h4: { fontSize: 18, fontWeight: 700, lineHeight: 1.4 },
    h5: { fontSize: 17, fontWeight: 700, lineHeight: 1.4 },
    h6: { fontSize: 15, fontWeight: 650, lineHeight: 1.5 },
    body1: { fontSize: 14, lineHeight: 1.8 },
    body2: { fontSize: 13, lineHeight: 1.75 },
    caption: { fontSize: 12, lineHeight: 1.6 },
    button: { fontSize: 13, fontWeight: 650, letterSpacing: 0, textTransform: "none" },
  },
  components: {
    MuiCssBaseline: {
      styleOverrides: {
        html: { fontSynthesis: "none", scrollBehavior: "smooth" },
        body: { backgroundColor: colors.bg, color: colors.text },
        "*": { boxSizing: "border-box" },
        ":focus-visible": { outline: "3px solid rgba(8, 127, 104, 0.35)", outlineOffset: 2 },
        "@media (prefers-reduced-motion: reduce)": { "*, *::before, *::after": { transition: "none !important", animation: "none !important", scrollBehavior: "auto !important" } },
      },
    },
    MuiButton: {
      defaultProps: { disableElevation: true },
      styleOverrides: {
        root: { borderRadius: radius.sm, textTransform: "none", minHeight: 40, paddingInline: 16, fontWeight: 650 },
        containedPrimary: { boxShadow: "0 6px 16px rgba(8, 127, 104, 0.18)", "&:hover": { backgroundColor: colors.brandHover, boxShadow: "0 8px 20px rgba(8, 127, 104, 0.22)" } },
        outlined: { borderColor: colors.borderStrong, "&:hover": { borderColor: colors.brand, backgroundColor: colors.brandTint } },
      },
    },
    MuiTextField: { defaultProps: { size: "small", variant: "outlined" } },
    MuiOutlinedInput: {
      styleOverrides: {
        root: { borderRadius: radius.sm, backgroundColor: colors.surface, minHeight: 42, "&:hover .MuiOutlinedInput-notchedOutline": { borderColor: colors.borderStrong } },
        notchedOutline: { borderColor: colors.border },
      },
    },
    MuiDialog: {
      styleOverrides: { paper: { borderRadius: radius.lg, boxShadow: shadow.float, border: "1px solid " + colors.border, backgroundImage: "none" } },
    },
    MuiDialogTitle: { styleOverrides: { root: { fontWeight: 750, padding: "22px 24px 12px" } } },
    MuiDialogContent: { styleOverrides: { root: { padding: "12px 24px 20px" } } },
    MuiDialogActions: { styleOverrides: { root: { padding: "14px 24px 22px" } } },
    MuiCard: {
      styleOverrides: { root: { borderRadius: radius.md, boxShadow: "none", border: "1px solid " + colors.border, backgroundImage: "none" } },
    },
    MuiPaper: {
      styleOverrides: { root: { backgroundImage: "none" } },
      defaultProps: { elevation: 0 },
    },
    MuiTableHead: {
      styleOverrides: { root: { "& .MuiTableCell-head": { backgroundColor: "#F5F8F6", color: colors.textSecondary, fontWeight: 700, fontSize: 12, borderBottom: "1px solid " + colors.border, whiteSpace: "nowrap" } } },
    },
    MuiTableCell: {
      styleOverrides: { root: { borderBottom: "1px solid " + colors.border, fontSize: 13, padding: "12px 16px", fontVariantNumeric: "tabular-nums" } },
    },
    MuiTableRow: {
      styleOverrides: { root: { transition: "background-color 140ms ease" }, hover: { "&:hover": { backgroundColor: "#F7FAF8" } } },
    },
    MuiChip: {
      styleOverrides: { root: { borderRadius: 8, fontWeight: 700, fontSize: 11, height: 26 }, label: { paddingInline: 9 } },
    },
    MuiTabs: { styleOverrides: { indicator: { backgroundColor: colors.brand, height: 3, borderRadius: 3 } } },
    MuiTab: { styleOverrides: { root: { textTransform: "none", fontWeight: 650, fontSize: 13, minHeight: 46 } } },
    MuiTooltip: { styleOverrides: { tooltip: { fontSize: 12, borderRadius: 8, backgroundColor: colors.sidebar, padding: "8px 11px" } } },
    MuiSnackbar: { styleOverrides: { root: { "& .MuiAlert-root": { borderRadius: 12, border: "1px solid " + colors.border } } } },
    MuiMenu: { styleOverrides: { paper: { borderRadius: 12, border: "1px solid " + colors.border, boxShadow: shadow.md, marginTop: 8 } } },
    MuiDrawer: { styleOverrides: { paper: { border: "none" } } },
    MuiAlert: {
      styleOverrides: {
        root: { borderRadius: 12, alignItems: "center" },
        standardError: { backgroundColor: colors.dangerTint, color: colors.text },
        standardWarning: { backgroundColor: colors.warningTint, color: colors.text },
        standardSuccess: { backgroundColor: colors.successTint, color: colors.text },
        standardInfo: { backgroundColor: colors.infoTint, color: colors.text },
      },
    },
    MuiLinearProgress: { styleOverrides: { root: { borderRadius: 6, backgroundColor: colors.border, height: 7 } } },
    MuiIconButton: { styleOverrides: { root: { borderRadius: 10 } } },
  },
});
