import { defineConfig } from "vite";
import react from "@vitejs/plugin-react";

export default defineConfig({
  plugins: [react()],
  server: {
    port: 3000,
    proxy: {
      "/api": "http://localhost:8000",
      "/auth": "http://localhost:8000",
      "/users": "http://localhost:8000",
      "/workflows": "http://localhost:8000",
      "/jira": "http://localhost:8000",
      "/stories": "http://localhost:8000",
      "/health": "http://localhost:8000",
    },
  },
});
