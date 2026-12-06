import { CssBaseline, ThemeProvider, createTheme } from "@mui/material";
import { useMemo } from "react";
import { theme as baseTheme } from "./design/theme";
import React from "react";
import ReactDOM from "react-dom/client";
import { BrowserRouter } from "react-router-dom";
import App from "./App";
import { ErrorBoundary } from "./components/ErrorBoundary";
import { AuthProvider } from "./auth";
import { I18nProvider, useI18n } from "./i18n";
import "./assets/fonts/fonts.css";
import "./index.css";

function AppRoot() {
  const { language } = useI18n();
  const theme = useMemo(() => createTheme(baseTheme, { direction: language === "ar" ? "rtl" : "ltr", typography: { fontFamily: language === "ar" ? baseTheme.typography.fontFamily : 'Inter, "Segoe UI", sans-serif' } }), [language]);
  return (
    <ThemeProvider theme={theme}>
      <CssBaseline />
      <BrowserRouter>
        <ErrorBoundary><AuthProvider><App /></AuthProvider></ErrorBoundary>
      </BrowserRouter>
    </ThemeProvider>
  );
}

ReactDOM.createRoot(document.getElementById("root")!).render(
  <React.StrictMode><I18nProvider><AppRoot /></I18nProvider></React.StrictMode>,
);
