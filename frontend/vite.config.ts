import { defineConfig } from "vite";
import react from "@vitejs/plugin-react";

// 开发模式：npm run dev 后访问 http://localhost:5173，/api 请求代理到后端 8000 端口
export default defineConfig({
  plugins: [react()],
  server: {
    host: true,
    port: 5173,
    proxy: {
      "/api": "http://127.0.0.1:8000",
    },
  },
});
