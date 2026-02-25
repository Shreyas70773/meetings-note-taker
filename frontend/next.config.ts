import type { NextConfig } from "next";

const nextConfig: NextConfig = {
  // Proxy API requests to the FastAPI backend in development
  async rewrites() {
    return [
      {
        source: "/api/bot/:path*",
        destination: "http://localhost:8000/api/bot/:path*",
      },
      {
        source: "/api/transcribe/:path*",
        destination: "http://localhost:8000/api/transcribe/:path*",
      },
      {
        source: "/api/summarize/:path*",
        destination: "http://localhost:8000/api/summarize/:path*",
      },
      {
        source: "/api/email/:path*",
        destination: "http://localhost:8000/api/email/:path*",
      },
    ];
  },
};

export default nextConfig;
