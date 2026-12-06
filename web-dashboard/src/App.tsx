import { AppBar, Box, Button, Drawer, List, ListItemButton, ListItemText, Toolbar, Typography } from "@mui/material";
import { Link, Navigate, Route, Routes, useLocation } from "react-router-dom";
import { useAuth } from "./auth";
import { hasPermission } from "./lib/api";
import { colors } from "./design/tokens";
import { LogoMark } from "./design/LogoMark";
import AlertsPage from "./pages/AlertsPage";
import DesignGalleryPage from "./pages/DesignGalleryPage";
import SignaturePrototypes from "./pages/SignaturePrototypes";
import { NotificationBell } from "./components/NotificationBell";
import ReportsPage from "./pages/ReportsPage";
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
import { RESOURCES } from "./resources";

const SPECIAL: Record<string, () => JSX.Element> = {
  stations: StationsPage,
  areas: AreasPage,
  boxes: BoxesPage,
  tariffs: TariffsPage,
  subscribers: SubscribersPage,
  subscriptions: SubscriptionsPage,
  meters: MetersPage,
  periods: PeriodsPage,
  readings: ReadingsPage,
  invoices: InvoicesPage,
  payments: PaymentsPage,
  alerts: AlertsPage,
  reports: ReportsPage,
};

const WIDTH = 224;

// تجميع القائمة الجانبية بعناوين أقسام (هيكل «غرفة التشغيل»)
const SECTIONS: { title: string; slugs: string[] }[] = [
  { title: "التشغيل", slugs: ["alerts", "readings", "meters", "issues", "maintenance"] },
  { title: "المالية", slugs: ["invoices", "payments", "reports"] },
  { title: "الخدمات", slugs: ["subscribers", "subscriptions", "complaints"] },
  { title: "الأساس", slugs: ["stations", "areas", "boxes", "tariffs", "periods"] },
];

function NavItem({ to, label, active }: { to: string; label: string; active: boolean }) {
  return (
    <ListItemButton
      component={Link}
      to={to}
      selected={active}
      sx={{
        py: 0.5, px: 2.5, borderRight: "3px solid transparent", color: colors.sidebarText,
        "&.Mui-selected": {
          color: colors.surface, bgcolor: colors.sidebarSelected, borderRightColor: colors.sidebarActive,
          "&:hover": { bgcolor: colors.sidebarSelected },
        },
        "&:hover": { bgcolor: colors.sidebarHover },
      }}
    >
      <ListItemText primary={label} primaryTypographyProps={{ fontSize: 13, fontWeight: active ? 600 : 400 }} />
    </ListItemButton>
  );
}

export default function App() {
  const { me, loading, signOut } = useAuth();
  const location = useLocation();
  if (loading) return <Typography sx={{ p: 4 }}>جارٍ التحميل...</Typography>;
  if (!me) return <Login />;

  const m = /^\/print\/(invoice|receipt)\/([0-9a-f-]{36})$/.exec(window.location.pathname);
  if (m) return <PrintPage kind={m[1] as "invoice" | "receipt"} id={m[2]} />;
  const visible = RESOURCES.filter((r) => hasPermission(me, r.permission));
  const bySlug = Object.fromEntries(visible.map((r) => [r.slug, r]));
  return (
    <Box sx={{ display: "flex" }}>
      <AppBar position="fixed" elevation={0} sx={{ zIndex: 1201, bgcolor: colors.surface, color: colors.text, borderBottom: `1px solid ${colors.border}` }}>
        <Toolbar variant="dense">
          <Box sx={{ flexGrow: 1, display: "flex", alignItems: "center", gap: 1.2 }}>
            <LogoMark size={24} fg={colors.brand} accent={colors.brand} />
            <Typography sx={{ fontWeight: 700, fontSize: 14 }}>PSS — لوحة شركة الكهرباء</Typography>
          </Box>
          <NotificationBell />
          <Typography sx={{ mx: 2, fontSize: 13, color: colors.textSecondary }}>{me.full_name}</Typography>
          <Button color="inherit" size="small" onClick={() => void signOut()}>خروج</Button>
        </Toolbar>
      </AppBar>
      <Drawer
        variant="permanent"
        anchor="right"
        sx={{ width: WIDTH, "& .MuiDrawer-paper": { width: WIDTH, bgcolor: colors.sidebar, color: colors.sidebarText } }}
      >
        <Toolbar variant="dense" />
        <Box sx={{ px: 2.5, py: 1.5, display: "flex", alignItems: "center", gap: 1.2, borderBottom: `1px solid ${colors.sidebarDivider}` }}>
          <LogoMark size={22} />
          <Box>
            <Typography sx={{ color: colors.surface, fontWeight: 700, fontSize: 13, lineHeight: 1.3 }}>شركة الكهرباء</Typography>
            <Typography sx={{ color: colors.sidebarMuted, fontSize: 10.5, lineHeight: 1.3 }}>محطة إب — IBB-01</Typography>
          </Box>
        </Box>
        <List dense disablePadding>
          <NavItem to="/" label="الرئيسية" active={location.pathname === "/"} />
          {SECTIONS.map((sec) => {
            const items = sec.slugs.map((s) => bySlug[s]).filter(Boolean);
            if (!items.length) return null;
            return (
              <Box key={sec.title}>
                <Typography sx={{ px: 2.5, pt: 1.5, pb: 0.5, fontSize: 10.5, color: colors.sidebarMuted }}>{sec.title}</Typography>
                {items.map((r) => (
                  <NavItem key={r.slug} to={`/${r.slug}`} label={r.title} active={location.pathname === `/${r.slug}`} />
                ))}
              </Box>
            );
          })}
        </List>
      </Drawer>
      <Box component="main" sx={{ flexGrow: 1, p: 3, minWidth: 0 }}>
        <Toolbar variant="dense" />
        <Routes>
          <Route path="/" element={<Dashboard />} />
            <Route path="/design" element={<DesignGalleryPage />} />
            <Route path="/signature-prototypes" element={<SignaturePrototypes />} />
          {visible.map((r) => {
            const Special = SPECIAL[r.slug];
            return <Route key={r.slug} path={`/${r.slug}`} element={Special ? <Special /> : <ResourcePage config={r} />} />;
          })}
          <Route path="*" element={<Navigate to="/" />} />
        </Routes>
      </Box>
    </Box>
  );
}
