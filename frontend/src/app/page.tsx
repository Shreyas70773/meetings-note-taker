"use client";

import { useState } from "react";
import { MeetingForm } from "@/components/meeting-form";
import { MeetingList } from "@/components/meeting-list";

export default function Home() {
  const [refreshKey, setRefreshKey] = useState(0);

  return (
    <div className="max-w-6xl mx-auto px-4 py-8">
      {/* Hero / Submit Section */}
      <section className="mb-12">
        <div className="text-center mb-8">
          <h2 className="text-3xl font-bold mb-3">
            Drop a meeting link. Get structured notes.
          </h2>
          <p className="text-gray-400 max-w-xl mx-auto">
            Paste your Zoom, Google Meet, or Teams link below. The bot joins,
            listens, transcribes locally, and generates notes with action items.
            Nothing leaves your infrastructure.
          </p>
        </div>

        <MeetingForm onSubmitted={() => setRefreshKey((k) => k + 1)} />
      </section>

      {/* Meeting History */}
      <section>
        <h3 className="text-lg font-semibold mb-4 text-gray-300">
          Recent Meetings
        </h3>
        <MeetingList key={refreshKey} />
      </section>
    </div>
  );
}
