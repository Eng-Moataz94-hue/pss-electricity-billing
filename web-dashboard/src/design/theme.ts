// سمة MUI من رموز «غرفة التشغيل». كل مكوّن مستخدم له تجاوز هنا.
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
  transitions: { duration: { shortest: 120, shorter: 150, short: 150, standard: 200, complex: 250, enteringScreen: 200, leavingScreen: 150 } },
  shadows: [
    "none", shadow.sm, shadow.sm, shadow.sm, shadow.sm, shadow.sm, shadow.sm, shadow.sm,
    shadow.sm, shadow.sm, shadow.sm, shadow.sm, shadow.sm, shadow.sm, shadow.sm, shadow.sm,
    shadow.sm, shadow.sm, shadow.sm, shadow.sm, shadow.sm, shadow.sm, shadow.sm, shadow.sm, shadow.sm,
  ],
  typography: {
    fontFamily,
    fontSize: 14,
    h1: { fontSize: 24, fontWeight: 600, lineHeight: 1.35 },
    h2: { fontSize: 24, fontWeight: 600, lineHeight: 1.35 },
    h3: { fontSize: 20, fontWeight: 600, lineHeight: 1.4 },
    h4: { fontSize: 16, fontWeight: 600, lineHeight: 1.4 },
    h5: { fontSize: 16, fontWeight: 600, lineHeight: 1.4 },
    h6: { fontSize: 14, fontWeight: 600, lineHeight: 1.4 },
    body1: { fontSize: 14, lineHeight: 1.7 },
    body2: { fontSize: 13, lineHeight: 1.7 },
    caption: { fontSize: 12, lineHeight: 1.6 },
    button: { fontSize: 13, fontWeight: 500, letterSpacing: 0 }, // لا تباعد أحرف على العربية أبدًا
  },
  components: {
    MuiCssBaseline: {
      styleOverrides: {
        html: { fontSynthesis: "none" }, // لا تثخين ولا إمالة مصطنعان
        body: { backgroundColor: colors.bg },
        ":focus-visible": { outline: `2px solid ${colors.brand}`, outlineOffset: 1 },
        "@media (prefers-reduced-motion: reduce)": { "*, *::before, *::after": { transition: "none !important", animation: "none !important", scrollBehavior: "auto !important" } },
      },
    },
    MuiButton: {
      defaultProps: { disableElevation: true },
      styleOverrides: {
        root: { borderRadius: radius.md, textTransform: "none", minHeight: 36 },
        containedPrimary: { "&:hover": { backgroundColor: colors.brandHover } },
      },
    },
    MuiTextField: { defaultProps: { size: "small", variant: "outlined" } },
    MuiOutlinedInput: {
      styleOverrides: {
        root: { borderRadius: radius.md, backgroundColor: colors.surface },
        notchedOutline: { borderColor: colors.border },
      },
    },
    MuiDialog: {
      styleOverrides: { paper: { borderRadius: radius.md, boxShadow: shadow.sm, border: `1px solid ${colors.border}` } },
    },
    MuiCard: {
      styleOverrides: { root: { borderRadius: radius.md, boxShadow: "none", border: `1px solid ${colors.border}` } },
    },
    MuiPaper: {
      styleOverrides: { root: { backgroundImage: "none" } },
      defaultProps: { elevation: 0 },
    },
    MuiTableHead: {
      styleOverrides: { root: { "& .MuiTableCell-head": { backgroundColor: colors.surfaceSubtle, color: colors.textSecondary, fontWeight: 600, fontSize: 12, borderBottom: `1px solid ${colors.border}` } } },
    },
    MuiTableCell: {
      styleOverrides: { root: { borderBottom: `1px solid ${colors.border}`, fontSize: 13, fontVariantNumeric: "tabular-nums" } },
    },
    MuiTableRow: {
      styleOverrides: { hover: { "&:hover": { backgroundColor: colors.surfaceSubtle } } },
    },
    MuiChip: {
      styleOverrides: { root: { borderRadius: radius.sm, fontWeight: 600, fontSize: 12 } },
    },
    MuiTabs: {
      styleOverrides: { indicator: { backgroundColor: colors.brand, height: 3 } },
    },
    MuiTab: {
      styleOverrides: { root: { textTransform: "none", fontWeight: 500, fontSize: 13, minHeight: 44 } },
    },
    MuiTooltip: {
      styleOverrides: { tooltip: { fontSize: 12, borderRadius: radius.sm, backgroundColor: colors.sidebar } },
    },
    MuiSnackbar: {
      styleOverrides: { root: { "& .MuiAlert-root": { borderRadius: radius.md, border: `1px solid ${colors.border}` } } },
    },
    MuiMenu: {
      styleOverrides: { paper: { borderRadius: radius.md, border: `1px solid ${colors.border}`, boxShadow: shadow.sm } },
    },
    MuiDrawer: {
      styleOverrides: { paper: { borderLeft: "none", borderRight: "none" } },
    },
    MuiAlert: {
      styleOverrides: {
        standardError: { backgroundColor: colors.dangerTint, color: colors.text },
        standardWarning: { backgroundColor: colors.warningTint, color: colors.text },
        standardSuccess: { backgroundColor: colors.successTint, color: colors.text },
        standardInfo: { backgroundColor: colors.infoTint, color: colors.text },
      },
    },
    MuiLinearProgress: {
      styleOverrides: { root: { borderRadius: radius.sm, backgroundColor: colors.border } },
    },
  },
});
