import { defineConfig } from "vite";
import react from "@vitejs/plugin-react-swc";
import path from "path";
import { componentTagger } from "lovable-tagger";

export default defineConfig(({ mode }) => ({
  server: {
    host: "::",
    port: 3001, // Frontend runs on 3001
    middlewareMode: false,
    allowedHosts: [".ngrok-free.app", ".lhr.life", "ceigall.roadvision.ai"],
    
    // NEW ADDITION: Allow importing files from outside the src/frontend folder
    fs: {
      allow: [".."], 
    },

    proxy: {
      "/api": {
        // CHANGE 1: Point to Port 8000 (Where Python is)
        target: "http://127.0.0.1:5001",
        changeOrigin: true,
        // CHANGE 2: Add the rewrite rule to fix the 404 error
        rewrite: (path) => path.replace(/^\/api/, "/api/v1"),
      },
      "/docs": {
        // CHANGE 3: Point to Port 8000 for Swagger UI
        target: "http://127.0.0.1:5001",
        changeOrigin: true,
        rewrite: (path) => path.replace(/^\/docs/, "/docs"),
      },
      "/pgadmin": {
        // Keep this as 5050 (Standard for PgAdmin)
        target: "http://127.0.0.1:5050",
        changeOrigin: true,
        rewrite: (path) => path.replace(/^\/pgadmin/, ""),
      }
    },
  },
  plugins: [react(), mode === "development" && componentTagger()].filter(Boolean),
  resolve: {
    alias: {
      "@": path.resolve(__dirname, "./src"),
    },
  },
}));