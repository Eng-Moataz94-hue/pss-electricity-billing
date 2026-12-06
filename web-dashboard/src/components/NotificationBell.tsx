// جرس الإشعارات (5-F2): عدد غير المقروء، قائمة منسدلة، تعليم كمقروء. استعلام دوري.
import { Badge, IconButton, Menu, MenuItem, Typography } from "@mui/material";
import { useState } from "react";
import { api } from "../lib/api";
import { colors } from "../design/tokens";
import { fmtDateTimeAden } from "../lib/day4";
import { POLL_MS, useResourceList } from "../lib/useResourceList";
import { i18nText } from "../i18n";

interface Notif { notification_id: string; title: string; body: string; is_read: boolean | null; sent_at: string | null }

export function NotificationBell() {
  const { rows, reload } = useResourceList<Notif>("/api/v1/notifications/me?limit=30", POLL_MS);
  const [anchor, setAnchor] = useState<HTMLElement | null>(null);
  const unread = rows.filter((n) => !n.is_read).length;
  async function markRead(n: Notif) {
    if (!n.is_read) { try { await api(`/api/v1/notifications/${n.notification_id}/read`, { method: "POST" }); } catch { /* يُعاد التحميل */ } reload(); }
  }
  return (
    <>
      <IconButton className="topbar-icon-button" color="inherit" aria-label={i18nText("الإشعارات")} title={i18nText("الإشعارات")} onClick={(e) => setAnchor(e.currentTarget)}>
        <Badge badgeContent={unread} color="error"><svg aria-hidden width="22" height="22" viewBox="0 0 24 24" fill="currentColor"><path d="M12 22a2.2 2.2 0 0 0 2.2-2.2h-4.4A2.2 2.2 0 0 0 12 22zm6.6-6.2V11c0-3.2-1.7-5.8-4.6-6.5V3.8a2 2 0 0 0-4 0v.7C7.1 5.200 5.4 7.800 5.400 11v4.800L3.500 17.700v1h17v-1l-1.900-1.900z"/></svg></Badge>
      </IconButton>
      <Menu anchorEl={anchor} open={!!anchor} onClose={() => setAnchor(null)} PaperProps={{ sx: { width: { xs: 310, sm: 380 }, maxHeight: 460, borderRadius: 3 } }}>
        {rows.length === 0 && <MenuItem disabled>{i18nText("لا توجد إشعارات")}</MenuItem>}
        {rows.map((n) => (
          <MenuItem key={n.notification_id} onClick={() => void markRead(n)} sx={{ whiteSpace: "normal", alignItems: "flex-start", background: n.is_read ? undefined : colors.infoTint }}>
            <div>
              <Typography variant="subtitle2">{n.title}</Typography>
              <Typography variant="body2">{n.body}</Typography>
              <Typography variant="caption" dir="ltr">{fmtDateTimeAden(n.sent_at)}</Typography>
            </div>
          </MenuItem>
        ))}
      </Menu>
    </>
  );
}
