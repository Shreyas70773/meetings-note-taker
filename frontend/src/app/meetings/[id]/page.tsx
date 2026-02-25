"use client";

import { useEffect, useState } from "react";
import { useParams } from "next/navigation";
import { getMeeting, getMeetingNotes, getTranscript } from "@/lib/api";
import type { Meeting, MeetingNotes, Transcript } from "@/lib/api";

export default function MeetingDetailPage() {
  const params = useParams();
  const meetingId = params.id as string;

  const [meeting, setMeeting] = useState<Meeting | null>(null);
  const [notes, setNotes] = useState<MeetingNotes | null>(null);
  const [transcript, setTranscript] = useState<Transcript | null>(null);
  const [activeTab, setActiveTab] = useState<"notes" | "transcript">("notes");
  const [loading, setLoading] = useState(true);

  useEffect(() => {
    async function load() {
      try {
        const m = await getMeeting(meetingId);
        setMeeting(m);

        try {
          const n = await getMeetingNotes(meetingId);
          setNotes(n);
        } catch {}

        try {
          const t = await getTranscript(meetingId);
          setTranscript(t);
        } catch {}
      } catch {
        // Meeting not found
      } finally {
        setLoading(false);
      }
    }
    load();
  }, [meetingId]);

  if (loading) {
    return (
      <div className="max-w-4xl mx-auto px-4 py-12 text-center text-gray-500">
        Loading...
      </div>
    );
  }

  if (!meeting) {
    return (
      <div className="max-w-4xl mx-auto px-4 py-12 text-center text-gray-500">
        Meeting not found.
      </div>
    );
  }

  return (
    <div className="max-w-4xl mx-auto px-4 py-8">
      {/* Back link */}
      <a
        href="/"
        className="text-sm text-gray-500 hover:text-gray-300 transition-colors mb-6 inline-block"
      >
        ← Back to meetings
      </a>

      {/* Meeting header */}
      <div className="mb-8">
        <h2 className="text-2xl font-bold mb-2">
          {meeting.title || "Untitled Meeting"}
        </h2>
        <div className="flex items-center gap-3 text-sm text-gray-400">
          <span>{meeting.platform.replace("_", " ")}</span>
          <span>•</span>
          <span>
            {new Date(meeting.created_at).toLocaleDateString("en-US", {
              weekday: "long",
              month: "long",
              day: "numeric",
              hour: "2-digit",
              minute: "2-digit",
            })}
          </span>
          {meeting.duration_minutes && (
            <>
              <span>•</span>
              <span>{meeting.duration_minutes} min</span>
            </>
          )}
        </div>
      </div>

      {/* Tab switcher */}
      <div className="flex gap-1 mb-6 border-b border-gray-800">
        <button
          onClick={() => setActiveTab("notes")}
          className={`px-4 py-2 text-sm font-medium border-b-2 transition-colors ${
            activeTab === "notes"
              ? "border-blue-500 text-blue-400"
              : "border-transparent text-gray-500 hover:text-gray-300"
          }`}
        >
          📝 Notes & Action Items
        </button>
        <button
          onClick={() => setActiveTab("transcript")}
          className={`px-4 py-2 text-sm font-medium border-b-2 transition-colors ${
            activeTab === "transcript"
              ? "border-blue-500 text-blue-400"
              : "border-transparent text-gray-500 hover:text-gray-300"
          }`}
        >
          📜 Full Transcript
        </button>
      </div>

      {/* Notes Tab */}
      {activeTab === "notes" && (
        <div className="space-y-6">
          {notes ? (
            <>
              {/* Summary */}
              <div className="bg-gray-900 border border-gray-800 rounded-xl p-6">
                <h3 className="text-lg font-semibold mb-3">Summary</h3>
                <p className="text-gray-300 leading-relaxed whitespace-pre-wrap">
                  {notes.summary}
                </p>
              </div>

              {/* Key Points */}
              {notes.key_points && notes.key_points.length > 0 && (
                <div className="bg-gray-900 border border-gray-800 rounded-xl p-6">
                  <h3 className="text-lg font-semibold mb-3">Key Points</h3>
                  <ul className="space-y-2">
                    {notes.key_points.map((point, i) => (
                      <li
                        key={i}
                        className="flex items-start gap-2 text-gray-300"
                      >
                        <span className="text-blue-400 mt-0.5">•</span>
                        {point}
                      </li>
                    ))}
                  </ul>
                </div>
              )}

              {/* Action Items */}
              {notes.action_items && notes.action_items.length > 0 && (
                <div className="bg-gray-900 border border-gray-800 rounded-xl p-6">
                  <h3 className="text-lg font-semibold mb-3">
                    Action Items / ToDos
                  </h3>
                  <div className="space-y-3">
                    {notes.action_items.map((item, i) => (
                      <div
                        key={i}
                        className="flex items-start gap-3 bg-gray-800/50 rounded-lg p-3"
                      >
                        <input
                          type="checkbox"
                          className="mt-1 rounded border-gray-600"
                        />
                        <div className="flex-1">
                          <p className="text-gray-200">{item.task}</p>
                          <div className="flex gap-3 mt-1">
                            {item.assignee && (
                              <span className="text-xs text-gray-500">
                                👤 {item.assignee}
                              </span>
                            )}
                            {item.priority && (
                              <span
                                className={`text-xs ${
                                  item.priority === "high"
                                    ? "text-red-400"
                                    : item.priority === "medium"
                                    ? "text-yellow-400"
                                    : "text-gray-400"
                                }`}
                              >
                                ⚡ {item.priority}
                              </span>
                            )}
                            {item.due_date && (
                              <span className="text-xs text-gray-500">
                                📅 {item.due_date}
                              </span>
                            )}
                          </div>
                        </div>
                      </div>
                    ))}
                  </div>
                </div>
              )}
            </>
          ) : (
            <div className="text-center py-12 text-gray-500">
              <p className="text-3xl mb-3">⏳</p>
              <p>Notes not available yet. Meeting may still be in progress.</p>
            </div>
          )}
        </div>
      )}

      {/* Transcript Tab */}
      {activeTab === "transcript" && (
        <div>
          {transcript ? (
            <div className="bg-gray-900 border border-gray-800 rounded-xl p-6">
              <div className="flex items-center justify-between mb-4">
                <h3 className="text-lg font-semibold">Full Transcript</h3>
                {transcript.language && (
                  <span className="text-xs bg-gray-800 text-gray-400 px-2 py-1 rounded">
                    Language: {transcript.language}
                  </span>
                )}
              </div>
              <div className="text-gray-300 leading-relaxed whitespace-pre-wrap text-sm font-mono">
                {transcript.raw_text}
              </div>
            </div>
          ) : (
            <div className="text-center py-12 text-gray-500">
              <p className="text-3xl mb-3">⏳</p>
              <p>Transcript not available yet.</p>
            </div>
          )}
        </div>
      )}
    </div>
  );
}
