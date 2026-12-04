import { defineConfig } from "vite";
import react from "@vitejs/plugin-react";
import { VitePWA } from "vite-plugin-pwa";

export default defineConfig({
  plugins: [
    react(),
    VitePWA({
      registerType: "autoUpdate",
      includeAssets: ["icons/icon.svg", "solver-assets/highs.wasm"],
      manifest: {
        name: "آدینه | فرمولاسیون جیره طیور",
        short_name: "آدینه",
        description: "سامانه تخصصی تحلیل و فرمولاسیون جیره طیور",
        lang: "fa",
        dir: "rtl",
        display: "standalone",
        start_url: "/",
        scope: "/",
        theme_color: "#123c32",
        background_color: "#f5f7f5",
        icons: [{ src: "/icons/icon.svg", sizes: "any", type: "image/svg+xml", purpose: "any maskable" }]
      },
      workbox: {
        globPatterns: ["**/*.{js,css,html,svg,png,ico,webmanifest,wasm,json}"],
        maximumFileSizeToCacheInBytes: 6_000_000,
        navigateFallback: "/index.html",
        cleanupOutdatedCaches: true
      },
      devOptions: { enabled: false }
    })
  ],
  server: { host: "0.0.0.0", port: 5173 },
  build: { target: "es2022", sourcemap: true }
});