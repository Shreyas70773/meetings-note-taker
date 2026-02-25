/**
 * API client for the Meeting Notes backend.
 */

const BACKEND_URL = process.env.NEXT_PUBLIC_API_URL || "http://localhost:8000";

export interface Meeting {
  id: string;
  platform: "zoom" | "google_meet" | "teams";
  meeting_link: string;
  title: string | null;
  status: string;
  started_at: string | null;
  ended_at: string | null;
  duration_minutes: number | null;
  created_at: string;
}

export interface MeetingListResponse {
  meetings: Meeting[];
  total: number;
}

export interface MeetingNotes {
  id: string;
  meeting_id: string;
  summary: string;
  action_items: ActionItem[] | null;
  key_points: string[] | null;
  created_at: string;
}

export interface ActionItem {
  task: string;
  assignee: string | null;
  priority: string | null;
  due_date: string | null;
}

export interface Transcript {
  id: string;
  meeting_id: string;
  raw_text: string;
  language: string | null;
  segments: TranscriptSegment[] | null;
  created_at: string;
}

export interface TranscriptSegment {
  start: number;
  end: number;
  text: string;
  speaker: string | null;
  language: string | null;
}

// --- API functions ---

export async function createMeeting(
  meetingLink: string,
  title?: string
): Promise<Meeting> {
  const res = await fetch(`${BACKEND_URL}/api/meetings`, {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify({ meeting_link: meetingLink, title }),
  });
  if (!res.ok) {
    const err = await res.json().catch(() => ({}));
    throw new Error(err.detail || "Failed to create meeting");
  }
  return res.json();
}

export async function listMeetings(
  skip = 0,
  limit = 20
): Promise<MeetingListResponse> {
  const res = await fetch(
    `${BACKEND_URL}/api/meetings?skip=${skip}&limit=${limit}`
  );
  if (!res.ok) throw new Error("Failed to fetch meetings");
  return res.json();
}

export async function getMeeting(id: string): Promise<Meeting> {
  const res = await fetch(`${BACKEND_URL}/api/meetings/${id}`);
  if (!res.ok) throw new Error("Meeting not found");
  return res.json();
}

export async function getMeetingNotes(
  meetingId: string
): Promise<MeetingNotes> {
  const res = await fetch(`${BACKEND_URL}/api/meetings/${meetingId}/notes`);
  if (!res.ok) throw new Error("Notes not available");
  return res.json();
}

export async function getTranscript(
  meetingId: string
): Promise<Transcript> {
  const res = await fetch(
    `${BACKEND_URL}/api/meetings/${meetingId}/transcript`
  );
  if (!res.ok) throw new Error("Transcript not available");
  return res.json();
}

export async function joinMeeting(meetingId: string) {
  const res = await fetch(`${BACKEND_URL}/api/bot/join`, {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify({ meeting_id: meetingId }),
  });
  if (!res.ok) {
    const err = await res.json().catch(() => ({}));
    throw new Error(err.detail || "Failed to join meeting");
  }
  return res.json();
}

export async function getBotStatus(meetingId: string) {
  const res = await fetch(`${BACKEND_URL}/api/bot/status/${meetingId}`);
  if (!res.ok) throw new Error("Failed to get bot status");
  return res.json();
}

export async function checkHealth() {
  const res = await fetch(`${BACKEND_URL}/health`);
  if (!res.ok) throw new Error("Backend is not healthy");
  return res.json();
}
