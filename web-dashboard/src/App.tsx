import { useMemo, useState } from "react";
import { Link, Navigate, Route, Routes, useLocation, useNavigate } from "react-router-dom";
import { useMediaQuery } from "@mui/material";
import { useAuth } from "./auth";
import { hasPermission } from "./lib/api";
import { LogoMark } from "./design/LogoMark";
import { NotificationBell } from "./components/NotificationBell";
import AlertsPage from "./pages/AlertsPage";
import DesignGalleryPage from "./pages/DesignGalleryPage";
import SignaturePrototypes from "./pages/SignaturePrototypes";
import ReportsPage from "./pages/ReportsPage";
import ReceiptBooksPage from "./pages/ReceiptBooksPage";
import AreasPage from "./pages/AreasPage";
import BoxesPage from "./pages/BoxesPage";
import Dashboard from "./pages/Dashboard";
import Login from "./pages/Login";
import ResourcePage from "./pages/ResourcePage";
import MetersPage from "./pages/MetersPage";
import InvoicesPage from "./pages/InvoicesPage";
import PaymentsPage from "./pages/PaymentsPage";
import PeriodsPage from "./pages/PeriodsPage";
import PrintPage from "./pages/PrintPage";
import ReadingsPage from "./pages/ReadingsPage";
import StationsPage from "./pages/StationsPage";
import SubscribersPage from "./pages/SubscribersPage";
import SubscriptionsPage from "./pages/SubscriptionsPage";
import TariffsPage from "./pages/TariffsPage";
import UsersPage from "./pages/UsersPage";
import RolesMatrixPage from "./pages/RolesMatrixPage";
import { RESOURCES } from "./resources";
import { i18nText, useI18n } from "./i18n";
import { alertBadgeText } from "./lib/alerts";
import { useOpenAlerts } from "./lib/useOpenAlerts";

const SPECIAL: Record<string, () => JSX.Element> = {
  stations: StationsPage, areas: AreasPage, boxes: BoxesPage, tariffs: TariffsPage,
  subscribers: SubscribersPage, subscriptions: SubscriptionsPage, meters: MetersPage,
  periods: PeriodsPage, readings: ReadingsPage, invoices: InvoicesPage,
  payments: PaymentsPage, alerts: AlertsPage, reports: ReportsPage, "receipt-books": ReceiptBooksPage,
  users: UsersPage, roles: RolesMatrixPage,
};

const SECTIONS = [
  { title: "مركز التشغيل", slugs: ["alerts", "readings", "meters", "issues", "maintenance"] },
  { title: "المالية والتحصيل", slugs: ["invoices", "payments", "receipt-books", "reports"] },
  { title: "خدمة المشتركين", slugs: ["subscribers", "subscriptions", "complaints"] },
  { title: "إعدادات الشبكة", slugs: ["stations", "areas", "boxes", "tariffs", "periods", "tamper-ledger"] },
  { title: "النظام", slugs: ["users", "roles"] },
];
const ICONS: Record<string, string> = {
  home: "M3 10.8 12 3l9 7.8v9.7a.5.5 0 0 1-.5.5h-6v-6h-5v6h-6a.5.5 0 0 1-.5-.5z",
  alerts: "M12 3a6 6 0 0 0-6 6v3.2c0 .8-.3 1.5-.9 2.1L4 15.5v1h16v-1l-1.1-1.2a3 3 0 0 1-.9-2.1V9a6 6 0 0 0-6-6zm-2.2 16a2.3 2.3 0 0 0 4.4 0",
  readings: "M4 5h16M4 12h16M4 19h16M8 3v4m8 3v4m-5 3v4",
  meters: "M12 3a9 9 0 1 0 9 9 9 9 0 0 0-9-9zm0 4v5l3.5 2",
  issues: "M12 3 2.8 19h18.4L12 3zm0 5v5m0 3v.2",
  maintenance: "M14.5 6.5a4 4 0 0 0-5 5L4 17l3 3 5.5-5.5a4 4 0 0 0 5-5L15 12l-3-3z",
  invoices: "M6 3h12v18l-3-2-3 2-3-2-3 2zM9 8h6m-6 4h6",
  payments: "M3 7h18v12H3zM3 10h18m-5 5h2",
  "receipt-books": "M5 3h14v18l-3-2-4 2-4-2-3 2zM8 8h8m-8 4h8",
  reports: "M4 20V4m0 16h17M7 16l4-5 3 2 5-7",
  subscribers: "M16 20v-1.5a4 4 0 0 0-4-4H7a4 4 0 0 0-4 4V20m7-9a4 4 0 1 0 0-8 4 4 0 0 0 0 8zm7-6a4 4 0 0 1 0 7m4 8v-1.5a4 4 0 0 0-3-3.9",
  subscriptions: "M4 5h16M4 12h16M4 19h16m-4-17 4 3-4 3",
  stations: "M4 20V8l8-5 8 5v12M8 20v-6h8v6M8 9h.01M12 9h.01M16 9h.01",
  areas: "M3 7 12 3l9 4-9 4-9-4zm0 5 9 4 9-4M3 17l9 4 9-4",
  boxes: "M4 6h16v13H4zM4 10h16M9 6v13",
  tariffs: "M4 5h16M4 12h16M4 19h16m-3-3 3 3-3 3",
  periods: "M4 5h16v16H4zM8 3v4m8-4v4M4 10h16",
  "tamper-ledger": "M12 3 4 6v6c0 5 3.4 8 8 10 4.6-2 8-5 8-10V6zM9 12l2 2 4-4",
  search: "m20 20-4.5-4.5M18 10a8 8 0 1 1-16 0 8 8 0 0 1 16 0z",
  menu: "M4 6h16M4 12h16M4 18h16",
  arrow: "M5 12h14m-6-6 6 6-6 6",
  pin: "M12 21s7-5.3 7-12a7 7 0 1 0-14 0c0 6.7 7 12 7 12zm0-9a3 3 0 1 0 0-6 3 3 0 0 0 0 6",
  users: "M16 20v-1.5a4 4 0 0 0-4-4H7a4 4 0 0 0-4 4V20m7-9a4 4 0 1 0 0-8 4 4 0 0 0 0 8zm7-6a4 4 0 0 1 0 7m4 8v-1.5a4 4 0 0 0-3-3.9",
  roles: "M12 3 4 6v6c0 5 3.4 8 8 10 4.6-2 8-5 8-10V6zM9 12l2 2 4-4",
};

function Glyph({ name, size = 18 }: { name: string; size?: number }) {
  const path = ICONS[name] ?? ICONS.home;
  return <svg width={size} height={size} viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="1.8" strokeLinecap="round" strokeLinejoin="round" aria-hidden="true"><path d={path} /></svg>;
}

function AppSidebar({ mobile, open, onClose, currentPath }: { mobile: boolean; open: boolean; onClose: () => void; currentPath: string }) {
  const { me, signOut } = useAuth();
  const visible = RESOURCES.filter((r) => hasPermission(me, r.permission));
  const bySlug = Object.fromEntries(visible.map((r) => [r.slug, r]));
  const initials = (me?.full_name ?? "PSS").trim().split(/\s+/).slice(0, 2).map((part) => part[0]).join("");
  // G1: شارة عدد التنبيهات المفتوحة على بند «الإنذارات» — تتحدث دوريًا كل POLL_MS.
  const alerts = useOpenAlerts(hasPermission(me, "alerts.view"));
  const alertsBadge = alertBadgeText(alerts.count, alerts.capped);
  return (
    <>
      {mobile && open && <button className="sidebar-backdrop" aria-label={i18nText("إغلاق القائمة")} onClick={onClose} />}
      <aside className={"app-sidebar" + (mobile && open ? " mobile-open" : "")}>
        <Link to="/" className="brand-lockup" onClick={onClose} style={{ textDecoration: "none" }}>
          <span className="brand-mark"><LogoMark size={27} fg="#B9EF75" accent="#B9EF75" /></span>
          <span><span className="brand-name">PSS</span><span className="brand-subtitle">POWER SYSTEMS SUITE</span></span>
        </Link>
        <div className="sidebar-caption">{i18nText("مساحة العمل")}</div>
        <Link to="/" onClick={onClose} className={"sidebar-link" + (currentPath === "/" ? " active" : "")}>
          <span className="sidebar-link-icon"><Glyph name="home" /></span><span>{i18nText("نظرة عامة")}</span>
        </Link>
        {SECTIONS.map((section) => {
          const items = section.slugs.map((slug) => bySlug[slug]).filter(Boolean);
          if (!items.length) return null;
          return <section key={section.title}>
            <div className="sidebar-caption">{i18nText(section.title)}</div>
            {items.map((item) => (
              <Link key={item.slug} to={"/" + item.slug} onClick={onClose}
                className={"sidebar-link" + (currentPath === "/" + item.slug ? " active" : "")}>
                <span className="sidebar-link-icon"><Glyph name={item.slug} /></span>
                <span className="sidebar-link-label">{i18nText(item.title)}</span>
                {item.slug === "alerts" && alertsBadge && (
                  <span className="sidebar-badge" aria-label={i18nText("عدد التنبيهات المفتوحة")} title={i18nText("عدد التنبيهات المفتوحة")}>
                    {alertsBadge}
                  </span>
                )}
              </Link>
            ))}
          </section>;
        })}
        <div className="sidebar-bottom">
          <div className="sim-mode-card">
            <div className="sim-mode-top"><span className="status-dot" /> {i18nText("بيئة محاكاة واختبار")}</div>
            <div className="sim-mode-copy">{i18nText("النظام يعمل ببيانات الاختبار والمحاكي إلى حين تركيب العدادات الميدانية.")}</div>
          </div>
          <div className="profile-chip">
            <div className="profile-avatar">{initials}</div>
            <div style={{ flex: 1, minWidth: 0 }}>
              <div className="profile-name">{me?.full_name ?? "مستخدم النظام"}</div>
              <div className="profile-role">{me?.is_super_admin ? "مدير النظام" : "مستخدم مصرح"}</div>
            </div>
            <button className="topbar-icon-button" aria-label={i18nText("تسجيل الخروج")} title={i18nText("تسجيل الخروج")} onClick={() => void signOut()}>
              <svg width="17" height="17" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="1.8" strokeLinecap="round"><path d="M10 17l5-5-5-5M15 12H3m9-8h7a2 2 0 0 1 2 2v12a2 2 0 0 1-2 2h-7" /></svg>
            </button>
          </div>
        </div>
      </aside>
    </>
  );
}

export default function App() {
  const { me, loading } = useAuth();
  const { language, toggleLanguage } = useI18n();
  const location = useLocation();
  const navigate = useNavigate();
  const mobile = useMediaQuery("(max-width: 980px)");
  const [mobileNavOpen, setMobileNavOpen] = useState(false);
  const [query, setQuery] = useState("");
  const [searchOpen, setSearchOpen] = useState(false);

  const visible = useMemo(() => RESOURCES.filter((r) => hasPermission(me, r.permission)), [me]);
  const searchResults = useMemo(() => {
    const term = query.trim().toLocaleLowerCase();
    if (!term) return [];
    return visible.filter((r) => i18nText(r.title).toLocaleLowerCase().includes(term)).slice(0, 5);
  }, [query, visible]);
  const printMatch = /^\/print\/(invoice|receipt)\/([0-9a-f-]{36})$/.exec(location.pathname);
  const routeResource = visible.find((r) => location.pathname === "/" + r.slug);
  const title = i18nText(routeResource?.title ?? (location.pathname === "/" ? "نظرة عامة" : location.pathname === "/design" ? "معرض التصميم" : "مساحة العمل"));
  const dateLabel = new Intl.DateTimeFormat(language === "ar" ? "ar-YE" : "en-GB", { timeZone: "Asia/Aden", weekday: "long", day: "numeric", month: "long" }).format(new Date());

  if (loading) return <div className="empty-state"><strong>{i18nText("تهيئة مساحة العمل")}</strong><span>{i18nText("يتم التحقق من الجلسة والصلاحيات...")}</span></div>;
  if (!me) return <Login />;
  if (printMatch) return <PrintPage kind={printMatch[1] as "invoice" | "receipt"} id={printMatch[2]} />;

  function chooseSearch(slug: string) {
    navigate("/" + slug);
    setQuery("");
    setSearchOpen(false);
    setMobileNavOpen(false);
  }

  return (
    <div className="app-shell">
      <AppSidebar mobile={mobile} open={mobileNavOpen} onClose={() => setMobileNavOpen(false)} currentPath={location.pathname} />
      <div className="app-main">
        <header className="app-topbar">
          <button className="mobile-menu-button" aria-label={i18nText("فتح القائمة")} onClick={() => setMobileNavOpen(true)}><Glyph name="menu" size={20} /></button>
          <div className="topbar-crumb">
            <span className="topbar-eyebrow">{i18nText("PSS / مركز عمليات الطاقة")}</span>
            <span className="topbar-title">{title}</span>
          </div>
          <div className="topbar-search">
            <span className="topbar-search-icon"><Glyph name="search" size={16} /></span>
            <input aria-label={i18nText("البحث عن صفحة")} placeholder={i18nText("ابحث عن صفحة...")} value={query}
              onFocus={() => setSearchOpen(true)}
              onChange={(event) => { setQuery(event.target.value); setSearchOpen(true); }}
              onKeyDown={(event) => { if (event.key === "Enter" && searchResults[0]) chooseSearch(searchResults[0].slug); if (event.key === "Escape") setSearchOpen(false); }} />
            {searchOpen && query.trim() && <div className="search-results">
              {searchResults.length ? searchResults.map((result) => (
                <button key={result.slug} className="search-result" onMouseDown={(event) => event.preventDefault()} onClick={() => chooseSearch(result.slug)}>
                  <span>{i18nText(result.title)}</span><Glyph name="arrow" size={14} />
                </button>
              )) : <div className="search-result">{i18nText("لا توجد صفحة مطابقة")}</div>}
            </div>}
          </div>
          <div className="station-pill"><Glyph name="pin" size={15} /><span>{i18nText("محطة إب")}</span><span className="station-pill-code">IBB-01</span></div>
          <button className="language-switch" type="button" onClick={toggleLanguage} aria-label={language === "ar" ? "Switch to English" : "التبديل إلى العربية"} title={language === "ar" ? "Switch to English" : "التبديل إلى العربية"}>{language === "ar" ? "EN" : "عربي"}</button>
          <NotificationBell />
          <div className="dashboard-date">{dateLabel}</div>
        </header>
        <main className="app-content" onClick={() => { if (searchOpen) setSearchOpen(false); }}>
          <Routes>
            <Route path="/" element={<Dashboard />} />
            <Route path="/design" element={<DesignGalleryPage />} />
            <Route path="/signature-prototypes" element={<SignaturePrototypes />} />
            {visible.map((resource) => {
              const Special = SPECIAL[resource.slug];
              return <Route key={resource.slug} path={"/" + resource.slug} element={Special ? <Special /> : <ResourcePage config={resource} />} />;
            })}
            <Route path="*" element={<Navigate to="/" replace />} />
          </Routes>
        </main>
      </div>
    </div>
  );
}
