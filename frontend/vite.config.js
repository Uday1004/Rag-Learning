import { defineConfig, loadEnv } from "vite";
import react from "@vitejs/plugin-react";

export default defineConfig(({ mode }) => {
  // read RAG_API_KEY from rag-project/.env (the key stays here, it never goes to the browser)
  const env = loadEnv(mode, "..", "");

  return {
    plugins: [react()],
    server: {
      proxy: {
        // browser calls /api/ask/stream -> this sends it to FastAPI /ask/stream with the key
        "/api": {
          target: "http://127.0.0.1:8000",
          rewrite: (path) => path.replace("/api", ""),
          headers: { "X-API-Key": env.RAG_API_KEY || "" },
        },
      },
    },
  };
});
