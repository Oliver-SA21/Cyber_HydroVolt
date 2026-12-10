import { defineConfig } from "vite";
import react from "@vitejs/plugin-react";

// Las llamadas /api hechas desde React se envían al backend local.
export default defineConfig({
  plugins: [react()],
  server: {
    proxy: {
      "/api": {
        target: "http://127.0.0.1:4000",
        changeOrigin: true,
      },
    },
  },
});
