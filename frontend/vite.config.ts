import { defineConfig } from "vite";
import react from "@vitejs/plugin-react-swc";
import path from "path";
import { createRequire } from "node:module";

const require = createRequire(import.meta.url);

// https://vitejs.dev/config/
export default defineConfig(({ mode }) => {
  const plugins = [react()];
  if (mode === "development") {
    try {
      const { componentTagger } = require("lovable-tagger");
      plugins.push(componentTagger());
    } catch {
      // lovable-tagger optional for dev tagging
    }
  }
  return {
    server: {
      host: "::",
      port: 8080,
      hmr: { overlay: false },
      proxy: {
        "/api": {
          target: "http://127.0.0.1:8000",
          changeOrigin: true,
          rewrite: (p) => p.replace(/^\/api/, ""),
        },
        "/papers": { target: "http://127.0.0.1:8000", changeOrigin: true },
        "/uploads": { target: "http://127.0.0.1:8000", changeOrigin: true },
        "/analysis": { target: "http://127.0.0.1:8000", changeOrigin: true },
        "/analyze": { target: "http://127.0.0.1:8000", changeOrigin: true },
        "/analytics": { target: "http://127.0.0.1:8000", changeOrigin: true },
        "/subjects/search": { target: "http://127.0.0.1:8000", changeOrigin: true },
        "/subjects": { target: "http://127.0.0.1:8000", changeOrigin: true },
        "/slots": { target: "http://127.0.0.1:8000", changeOrigin: true },
        "/auto-map": { target: "http://127.0.0.1:8000", changeOrigin: true },
        "/stats": { target: "http://127.0.0.1:8000", changeOrigin: true },
        "/visitors": { target: "http://127.0.0.1:8000", changeOrigin: true },
      },
    },
    plugins,
    resolve: {
      alias: { "@": path.resolve(__dirname, "./src") },
    },
  };
});
