import react from "@vitejs/plugin-react";
import { defineConfig, loadEnv } from "vite";

// خادم التطوير:
// - allowedHosts: يسمح بنطاقات المعاينة (*.e2b.app) إلى جانب localhost. لا أثر على build.
// - proxy: يوجّه /api إلى الباكند من نفس الأصل، فلا يستدعي المتصفح localhost مباشرة من
//   نطاق معاينة مختلف (المتطلب: المتصفح لا يتصل بـ localhost). عنوان الباكند من VITE_DEV_PROXY_TARGET
//   وإلا فالقيمة الافتراضية http://localhost:8000.
export default defineConfig(({ mode }) => {
  const env = loadEnv(mode, process.cwd(), "");
  return {
    plugins: [react()],
    server: {
      port: 5173,
      allowedHosts: [".e2b.app", ".e2b.dev", "localhost"],
      proxy: {
        "/api": {
          target: env.VITE_DEV_PROXY_TARGET || "http://localhost:8000",
          changeOrigin: true,
        },
      },
    },
  };
});
