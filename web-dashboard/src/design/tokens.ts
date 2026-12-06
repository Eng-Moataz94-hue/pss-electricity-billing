// رموز التصميم — الاتجاه A «غرفة التشغيل». المصدر الوحيد للحقيقة البصرية.
// التباين محسوب فعليًا (WCAG 2.2): انظر steps/design/phase2-foundations.md.
export const colors = {
  bg: "#F2F5F6",            // خلفية التطبيق (حياد مصبوغ بارد)
  surface: "#FFFFFF",
  surfaceSubtle: "#F7FAFA", // ترويسات الجداول
  border: "#DCE4E7",
  borderStrong: "#B9C7CC",
  text: "#17242E",          // 15.81 على السطح
  textSecondary: "#5C707A", // 5.18 على السطح
  textDisabled: "#94A5AD",
  brand: "#0E6E6B",         // 6.07 على السطح
  brandHover: "#0A5754",    // 8.39 (أبيض عليه)
  brandTint: "#E3F0EF",
  sidebar: "#17242E",
  sidebarSelected: "#1F323C", // خلفية العنصر النشط
  sidebarHover: "#1C2C35",
  sidebarDivider: "#2A3A44",
  sidebarMuted: "#6E8593",   // عناوين الأقسام والسطر الثانوي
  sidebarText: "#C7D2D8",   // 10.27 على القائمة
  sidebarActive: "#2FA79F", // 5.38 على القائمة
  success: "#17754F",       // 5.69
  successTint: "#E4F0EA",
  warning: "#B97A10",       // مؤشرات كبيرة فقط (3.59)
  warningText: "#9A6A0D",   // نص التحذير 4.73
  warningTint: "#F7EFDD",
  danger: "#C0392B",        // 5.44
  dangerTint: "#F8E9E7",
  info: "#17617A",          // 6.94
  infoTint: "#E5EEF2",
} as const;

export const space = [0, 4, 8, 12, 16, 24, 32, 48] as const; // شبكة 4/8 صارمة

export const radius = { sm: 2, md: 4 } as const; // مستويان فقط، يُغيَّران بقصد

export const fontFamily = '"IBM Plex Sans Arabic", "Segoe UI", sans-serif';

export const typeScale = {
  // أحجام محددة فقط: 12/13/14/16/20/24/32
  caption: { fontSize: 12, lineHeight: 1.6 },
  body2: { fontSize: 13, lineHeight: 1.7 },
  body1: { fontSize: 14, lineHeight: 1.7 },
  subtitle: { fontSize: 16, lineHeight: 1.4 },
  h3: { fontSize: 20, lineHeight: 1.4 },
  h2: { fontSize: 24, lineHeight: 1.35 },
  metric: { fontSize: 32, lineHeight: 1.2 },
} as const;

export const shadow = {
  none: "none",
  sm: "0 1px 2px rgba(23, 36, 46, 0.06)", // مستوى واحد خفيف فقط
} as const;
