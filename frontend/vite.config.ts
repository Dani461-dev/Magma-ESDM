import react from "@vitejs/plugin-react";
import tailwindcss from "@tailwindcss/vite";
import { defineConfig } from "vite";

// base './' keeps asset URLs working when bundled into Capacitor/Electron (file://)
export default defineConfig({
  plugins: [react(), tailwindcss()],
  base: "./",
  server: {
    host: true,
    port: 5173,
  },
});
