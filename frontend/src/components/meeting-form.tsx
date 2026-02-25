"use client";

import { useState } from "react";
import { createMeeting, joinMeeting } from "@/lib/api";

interface MeetingFormProps {
  onSubmitted?: () => void;
}

export function MeetingForm({ onSubmitted }: MeetingFormProps) {
  const [link, setLink] = useState("");
  const [title, setTitle] = useState("");
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const [success, setSuccess] = useState<string | null>(null);

  const detectPlatform = (url: string): string | null => {
    if (url.includes("zoom.us") || url.includes("zoom.com")) return "zoom";
    if (url.includes("meet.google.com")) return "google_meet";
    if (url.includes("teams.microsoft.com") || url.includes("teams.live.com"))
      return "teams";
    return null;
  };

  const platformLabel: Record<string, { emoji: string; name: string }> = {
    zoom: { emoji: "📹", name: "Zoom" },
    google_meet: { emoji: "🟢", name: "Google Meet" },
    teams: { emoji: "🟣", name: "Microsoft Teams" },
  };

  const detectedPlatform = detectPlatform(link);

  const handleSubmit = async (e: React.FormEvent) => {
    e.preventDefault();
    setError(null);
    setSuccess(null);

    if (!link.trim()) {
      setError("Please paste a meeting link.");
      return;
    }

    if (!detectedPlatform) {
      setError(
        "Unsupported link. Please use a Zoom, Google Meet, or Teams link."
      );
      return;
    }

    setLoading(true);
    try {
      const meeting = await createMeeting(link.trim(), title.trim() || undefined);
      // Dispatch bot to join
      await joinMeeting(meeting.id);
      setSuccess(
        `✅ Meeting created! Bot is joining your ${platformLabel[detectedPlatform].name} meeting.`
      );
      setLink("");
      setTitle("");
      onSubmitted?.();
    } catch (err: any) {
      setError(err.message || "Something went wrong.");
    } finally {
      setLoading(false);
    }
  };

  return (
    <form
      onSubmit={handleSubmit}
      className="max-w-xl mx-auto bg-gray-900 border border-gray-800 rounded-xl p-6 space-y-4"
    >
      {/* Meeting Link */}
      <div>
        <label
          htmlFor="meeting-link"
          className="block text-sm font-medium text-gray-300 mb-1"
        >
          Meeting Link
        </label>
        <div className="relative">
          <input
            id="meeting-link"
            type="url"
            value={link}
            onChange={(e) => setLink(e.target.value)}
            placeholder="https://zoom.us/j/1234567890 or meet.google.com/abc-defg-hij"
            className="w-full bg-gray-800 border border-gray-700 rounded-lg px-4 py-3 text-gray-100 placeholder-gray-500 focus:outline-none focus:ring-2 focus:ring-blue-500 focus:border-transparent"
          />
          {detectedPlatform && (
            <span className="absolute right-3 top-1/2 -translate-y-1/2 text-sm bg-gray-700 px-2 py-0.5 rounded-full">
              {platformLabel[detectedPlatform].emoji}{" "}
              {platformLabel[detectedPlatform].name}
            </span>
          )}
        </div>
      </div>

      {/* Optional Title */}
      <div>
        <label
          htmlFor="meeting-title"
          className="block text-sm font-medium text-gray-300 mb-1"
        >
          Title{" "}
          <span className="text-gray-500 font-normal">(optional)</span>
        </label>
        <input
          id="meeting-title"
          type="text"
          value={title}
          onChange={(e) => setTitle(e.target.value)}
          placeholder="Sprint Planning, 1:1 with Alex, etc."
          className="w-full bg-gray-800 border border-gray-700 rounded-lg px-4 py-3 text-gray-100 placeholder-gray-500 focus:outline-none focus:ring-2 focus:ring-blue-500 focus:border-transparent"
        />
      </div>

      {/* Error / Success Messages */}
      {error && (
        <div className="bg-red-900/30 border border-red-800 text-red-300 text-sm rounded-lg px-4 py-3">
          {error}
        </div>
      )}
      {success && (
        <div className="bg-green-900/30 border border-green-800 text-green-300 text-sm rounded-lg px-4 py-3">
          {success}
        </div>
      )}

      {/* Submit */}
      <button
        type="submit"
        disabled={loading || !link.trim()}
        className="w-full bg-blue-600 hover:bg-blue-500 disabled:bg-gray-700 disabled:text-gray-500 text-white font-medium py-3 px-4 rounded-lg transition-colors cursor-pointer disabled:cursor-not-allowed"
      >
        {loading ? (
          <span className="flex items-center justify-center gap-2">
            <span className="animate-spin">⏳</span> Sending bot...
          </span>
        ) : (
          "🤖 Send Bot to Meeting"
        )}
      </button>
    </form>
  );
}
