import { NextResponse } from "next/server";

export async function GET() {
  // Check backend health
  let backendStatus = "unknown";
  try {
    const res = await fetch("http://localhost:8000/health", {
      cache: "no-store",
    });
    if (res.ok) {
      const data = await res.json();
      backendStatus = data.status;
    } else {
      backendStatus = "unhealthy";
    }
  } catch {
    backendStatus = "unreachable";
  }

  return NextResponse.json({
    status: "healthy",
    service: "meeting-notes-frontend",
    version: "0.1.0",
    backend: backendStatus,
  });
}
