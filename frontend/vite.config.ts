import react from "@vitejs/plugin-react";
import { defineConfig } from "vite";

// En développement (`npm run dev`), les appels /api sont relayés vers l'API FastAPI.
export default defineConfig({
  plugins: [react()],
  server: {
    port: 5173,
    proxy: { "/api": "http://localhost:8000" },
  },
});
