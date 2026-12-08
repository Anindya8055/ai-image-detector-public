import { defineConfig } from "vite";
import react from "@vitejs/plugin-react";

// No dev proxy: the API paths (/detect, /history, ...) intentionally match the frontend's
// own SPA routes, so a same-origin proxy would intercept direct browser navigation to those
// routes. The frontend instead calls the backend directly via VITE_API_BASE_URL (see src/services/api.ts).
export default defineConfig({
  plugins: [react()],
  server: {
    port: 5173,
  },
});
