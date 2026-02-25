import type { Metadata } from "next";
import { Inter } from "next/font/google";
import "./globals.css";

const inter = Inter({ subsets: ["latin"] });

export const metadata: Metadata = {
  title: "Meeting Notes Agent",
  description: "Privacy-first meeting intelligence — transcribe, summarize, and share meeting notes.",
};

export default function RootLayout({
  children,
}: Readonly<{
  children: React.ReactNode;
}>) {
  return (
    <html lang="en" suppressHydrationWarning>
      <body suppressHydrationWarning className={`${inter.className} bg-gray-950 text-gray-100 antialiased`}>
        <div className="min-h-screen flex flex-col">
          {/* Header */}
          <header className="border-b border-gray-800 bg-gray-950/80 backdrop-blur-sm sticky top-0 z-50">
            <div className="max-w-6xl mx-auto px-4 py-4 flex items-center justify-between">
              <div className="flex items-center gap-3">
                <span className="text-2xl">🎙️</span>
                <h1 className="text-xl font-semibold tracking-tight">
                  Meeting Notes
                </h1>
              </div>
              <div className="flex items-center gap-2">
                <span className="text-xs text-gray-500 bg-gray-800 px-2 py-1 rounded-full">
                  v0.1.0 — Local & Private
                </span>
              </div>
            </div>
          </header>

          {/* Main content */}
          <main className="flex-1">
            {children}
          </main>

          {/* Footer */}
          <footer className="border-t border-gray-800 py-4">
            <div className="max-w-6xl mx-auto px-4 text-center text-xs text-gray-600">
              Privacy-first meeting intelligence. All transcription runs locally.
            </div>
          </footer>
        </div>
      </body>
    </html>
  );
}
