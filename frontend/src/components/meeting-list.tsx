"use client";

import { useEffect, useState, useCallback } from "react";
import { listMeetings, type Meeting } from "@/lib/api";

const statusConfig: Record<
  string,
  { label: string; color: string; bg: string }
> = {
  pending: { label: "Pending", color: "text-yellow-400", bg: "bg-yellow-400/10" },
  joining: { label: "Joining...", color: "text-blue-400", bg: "bg-blue-400/10" },
  in_progress: { label: "In Progress", color: "text-green-400", bg: "bg-green-400/10" },
  transcribing: { label: "Transcribing", color: "text-purple-400", bg: "bg-purple-400/10" },
  summarizing: { label: "Summarizing", color: "text-indigo-400", bg: "bg-indigo-400/10" },
  completed: { label: "Completed", color: "text-emerald-400", bg: "bg-emerald-400/10" },
  failed: { label: "Failed", color: "text-red-400", bg: "bg-red-400/10" },
};

const platformConfig: Record<string, { emoji: string; name: string }> = {
  zoom: { emoji: "📹", name: "Zoom" },
  google_meet: { emoji: "🟢", name: "Google Meet" },
  teams: { emoji: "🟣", name: "Teams" },
};

function StatusBadge({ status }: { status: string }) {
  const config = statusConfig[status] || {
    label: status,
    color: "text-gray-400",
    bg: "bg-gray-400/10",
  };
  const isActive = ["joining", "in_progress", "transcribing", "summarizing"].includes(status);
  return (
    <span
      className={`inline-flex items-center gap-1.5 text-xs font-medium px-2.5 py-1 rounded-full ${config.color} ${config.bg}`}
    >
      <span
        className={`w-1.5 h-1.5 rounded-full ${config.color.replace("text-", "bg-")} ${isActive ? "animate-pulse" : ""}`}
      />
      {config.label}
    </span>
  );
}

function MeetingCard({ meeting }: { meeting: Meeting }) {
  const platform = platformConfig[meeting.platform] || {
    emoji: "🔗",
    name: meeting.platform,
  };
  const [dateStr, setDateStr] = useState("");

  useEffect(() => {
    setDateStr(
      new Date(meeting.created_at).toLocaleDateString("en-US", {
        month: "short",
        day: "numeric",
        hour: "2-digit",
        minute: "2-digit",
      })
    );
  }, [meeting.created_at]);

  return (
    <div className="bg-gray-900 border border-gray-800 rounded-xl p-4 hover:border-gray-700 transition-colors">
      <div className="flex items-start justify-between gap-3">
        <div className="flex-1 min-w-0">
          <div className="flex items-center gap-2 mb-1">
            <span>{platform.emoji}</span>
            <h4 className="font-medium text-gray-200 truncate">
              {meeting.title || "Untitled Meeting"}
            </h4>
          </div>
          <p className="text-xs text-gray-500 truncate">{meeting.meeting_link}</p>
          <div className="flex items-center gap-3 mt-2">
            <span className="text-xs text-gray-500">{dateStr}</span>
            {meeting.duration_minutes && (
              <span className="text-xs text-gray-500">
                {meeting.duration_minutes} min
              </span>
            )}
          </div>
        </div>
        <StatusBadge status={meeting.status} />
      </div>

      {/* Action row — show View Notes button when completed */}
      {meeting.status === "completed" && (
        <div className="mt-3 pt-3 border-t border-gray-800">
          <a
            href={`/meetings/${meeting.id}`}
            className="text-sm text-blue-400 hover:text-blue-300 transition-colors"
          >
            View Notes →
          </a>
        </div>
      )}
    </div>
  );
}

export function MeetingList() {
  const [meetings, setMeetings] = useState<Meeting[]>([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);

  const loadMeetings = useCallback(async () => {
    try {
      const data = await listMeetings();
      setMeetings(data.meetings);
      setError(null);
    } catch (err: any) {
      setError("Could not load meetings. Is the backend running?");
    } finally {
      setLoading(false);
    }
  }, []);

  useEffect(() => {
    loadMeetings();
  }, [loadMeetings]);

  // Auto-refresh every 5 seconds when any meeting is in an active state
  useEffect(() => {
    const hasActiveMeeting = meetings.some((m) =>
      ["joining", "in_progress", "transcribing", "summarizing"].includes(m.status)
    );
    if (!hasActiveMeeting) return;

    const interval = setInterval(loadMeetings, 5000);
    return () => clearInterval(interval);
  }, [meetings, loadMeetings]);

  if (loading) {
    return (
      <div className="text-center py-8 text-gray-500">Loading meetings...</div>
    );
  }

  if (error) {
    return (
      <div className="bg-red-900/20 border border-red-800/50 rounded-xl p-4 text-sm text-red-300">
        {error}
      </div>
    );
  }

  if (meetings.length === 0) {
    return (
      <div className="text-center py-12 text-gray-500">
        <p className="text-4xl mb-3">📝</p>
        <p>No meetings yet. Paste a link above to get started.</p>
      </div>
    );
  }

  return (
    <div className="grid gap-3">
      {meetings.map((meeting) => (
        <MeetingCard key={meeting.id} meeting={meeting} />
      ))}
    </div>
  );
}
