# Research

> Fill this out SECOND. Know the landscape before designing anything.

## Existing Solutions
<!-- What already exists that solves this or is adjacent? List with links. -->

| Tool | What it does | Why we're not using it / what we're taking from it |
|------|-------------|-----------------------------------------------------|
| Otter.ai | AI meeting transcription, summary, action items | Sends data to third-party servers — privacy risk for enterprise use |
| Fireflies.ai | Joins meetings, transcribes, summarizes, integrates with CRMs | Third-party data processing — not self-hosted |
| Microsoft Copilot (Teams) | In-meeting transcription and summaries in Teams | Locked to Microsoft ecosystem only; no Zoom/Meet support |
| Google Meet transcription | Built-in transcription for Google Meet | Google-only; no cross-platform; limited summarization |
| Zoom AI Companion | Zoom's native meeting summary tool | Zoom-only; data stays in Zoom's cloud |
| Recall.ai | API for building meeting bots (Zoom, Meet, Teams) | Potential building block — provides bot infrastructure we could use |
| [TBD] | [TBD] | [TBD] |

## Technical Feasibility Notes
<!-- Any APIs, services, or constraints we discovered during research -->

- **Zoom Bot API:** Zoom allows bots to join meetings via their API. Requires a Zoom App with appropriate scopes. Rate limits apply.
- **Google Meet:** Joining programmatically is harder. May require Puppeteer/browser automation or Google Workspace API integration.
- **Microsoft Teams:** Teams Bot Framework allows bots to join calls. Requires Azure AD app registration.
- **Speech-to-Text:** Options include Whisper (local, privacy-friendly), Google Cloud Speech, Azure Speech Services, or Deepgram. Whisper is the privacy-first choice.
- **Hindi + English:** Whisper supports both languages well. Need to handle code-switching (mixing Hindi and English in the same sentence).
- **Email Sending:** Standard SMTP or a service like Resend, SendGrid, or Amazon SES.
- [TBD] More feasibility research needed on meeting platform bot APIs.

## Relevant Libraries / Frameworks
<!-- What packages or tools will likely help us? -->

| Library | Purpose | Notes |
|---------|---------|-------|
| OpenAI Whisper / faster-whisper | Speech-to-text (local, privacy-first) | Supports English + Hindi; can run on GPU |
| Puppeteer / Playwright | Browser automation for joining meetings | Useful for Google Meet especially |
| Recall.ai SDK | Meeting bot infrastructure | [TBD] — evaluate if this accelerates dev |
| Next.js | Frontend framework | Creator preference if using React |
| Node.js / Python (FastAPI) | Backend server | [TBD] — decide in architecture |
| Nodemailer / Resend | Email delivery | For sending meeting notes to participants |
| LangChain / LlamaIndex | LLM orchestration for summarization | [TBD] — evaluate need |
| OpenAI / Anthropic API | LLM for summarization and action item extraction | [TBD] — model choice in architecture |
| FFmpeg | Audio processing | Extract audio from meeting recordings |

## MCP Opportunities Identified
<!-- Any MCP servers that could accelerate this project? Flag here, details go in mcp.md -->

- **File System MCP** — for reading/writing project files during development
- **GitHub MCP** — for managing the repo during build
- **Browser MCP (Playwright)** — potentially useful for testing meeting join flows
- **Database MCP** — for querying stored meeting data during development
- **Email MCP** — [TBD] for testing email flows
- [TBD] — further MCP scan needed

## Key Learnings
<!-- Anything surprising or important discovered during research -->

- [TBD] — To be filled after dedicated research session
- Most existing tools are SaaS-first with no self-hosted option — validates the privacy angle
- Whisper model is the clear winner for privacy-first transcription (runs locally)
- Joining Google Meet programmatically is the hardest of the three platforms
- Code-switching (Hindi ↔ English) in transcription is a real challenge but Whisper handles it reasonably well


Engineering and Feasibility Analysis for a Privacy-First, Self-Hosted Meeting Intelligence System
The contemporary professional environment is increasingly defined by the transition from physical boardrooms to distributed digital conferencing platforms. This shift has necessitated the emergence of meeting assistants—AI-driven tools capable of transcribing, diarizing, and summarizing complex multi-party discussions. However, the prevalence of cloud-based Software-as-a-Service (SaaS) solutions for these tasks has introduced significant privacy risks, particularly for organizations handling sensitive proprietary data, legal discussions, or protected health information. The following analysis examines the technical feasibility and architectural requirements for a fully self-hosted, privacy-first meeting assistant capable of operating across Zoom, Google Meet, and Microsoft Teams while providing specialized support for Hindi-English code-switched transcription.

The Architecture of Data Sovereignty: Privacy-First Design Principles
A privacy-first meeting assistant must ensure that all data—including raw audio streams, intermediate transcription fragments, and final meeting summaries—never leaves the local or organization-controlled infrastructure. This requirement dictates a move away from popular cloud APIs like OpenAI's Whisper API or AssemblyAI in favor of local inference engines and containerized deployment models. The core technical stack for such a system involves a multi-layered architecture comprising an orchestration layer for calendar synchronization, a capture layer for media ingestion, an inference layer for speech-to-text and diarization, and a persistence layer for secure local storage.   

The feasibility of this approach is underscored by the maturation of open-source models like OpenAI’s Whisper, which can now be run with high efficiency on consumer-grade hardware through optimization frameworks such as faster-whisper and whisper.cpp. Systems like Meetily and Scriberr provide the foundational blueprints for such architectures, demonstrating that 100% local processing is not only possible but increasingly competitive with cloud-based alternatives in terms of accuracy and latency.   

Privacy Component	Cloud-Based Assistant	Self-Hosted Assistant	Regulatory Impact
Data Residency	Provider's Cloud (Global)	Local Hardware/Private Cloud	Facilitates GDPR/HIPAA compliance
Model Inference	API Call (Third-party)	Local GPU/CPU	Zero exposure of raw audio to vendors
Data Retention	Provider-controlled policies	User-controlled local DB	Complete data sovereignty
Encryption	Managed by Provider	User-managed keys (Local)	Enhanced security posture
Automated Meeting Orchestration and Calendar Integration
The utility of a meeting assistant is largely dependent on its ability to autonomously identify, join, and record scheduled meetings. This requires deep integration with organizational calendars such as Google Calendar and Microsoft Outlook. The technical feasibility of this orchestration relies on utilizing official REST APIs to monitor event schedules and extract meeting URIs.   

Google Calendar and Microsoft Outlook API Interfacing
For Google Calendar, integration is achieved through the Google Workspace APIs, requiring an OAuth 2.0 flow to obtain the necessary permissions to read primary and secondary calendars. The Model Context Protocol (MCP) has recently emerged as a standardized way to facilitate these connections, with servers like mcp-google-calendar-plus offering tools for AI agents to list events, check availability, and identify upcoming meeting links.   

Similarly, Microsoft Outlook integration utilizes the Microsoft Graph API. This interface allows the assistant to subscribe to change notifications (webhooks), ensuring it remains updated when meetings are rescheduled or cancelled. For organizations requiring even stricter privacy, a local-first alternative for Windows environments involves the use of the Outlook COM interface, which communicates directly with the local Outlook client application without external internet transmission.   

Bot Dispatch and Lifecycle Management
Once a meeting URI is identified, the assistant must dispatch a virtual participant or "bot" to join the call. This dispatch mechanism varies by platform. For Google Meet, a headless browser controlled via Playwright or Puppeteer is the most common approach. The bot must handle the logic of the "green room," which involves navigating the preview tile to mute the microphone and camera before clicking the "Join Now" button.   

Managing the lifecycle of these bots requires a robust job queue and containerization strategy. Each meeting session should ideally run in an isolated Docker container to prevent audio cross-contamination and resource contention. The use of the NVIDIA Container Toolkit allows these isolated containers to share the host's GPU resources for the transcription phase, while maintaining strict process isolation for the capture and browser automation phases.   

Robust Audio Capture and Virtualized Media Pipelines
Capturing high-quality audio from a digital conference in a headless environment is perhaps the most significant engineering hurdle for a self-hosted assistant. Since a headless browser does not output to a physical speaker, the audio must be redirected through a virtual media pipeline.   

Virtual Audio Devices and PulseAudio Routing
In a Linux-based container environment, PulseAudio is the industry-standard tool for virtual audio routing. The process involves creating a "null-sink" (a virtual output device) and a "loopback" device that connects the monitor of that null-sink to a virtual input. When the headless browser joins a meeting, its tab audio is directed to this null-sink. An capture utility, typically FFmpeg, then listens to the monitor of that sink to record or stream the raw audio data for transcription.   

The technical specification for this capture involves specific PulseAudio configurations within the Dockerfile to ensure that the PULSE_SERVER is scoped correctly to the container's local socket.   

Bash
# Example PulseAudio configuration for isolated container capture
pulseaudio -D --exit-idle-time=-1
pactl load-module module-null-sink sink_name=virtual_speaker sink_properties=device.description="Virtual_Speaker"
pactl load-module module-virtual-source source_name=virtual_mic master=virtual_speaker.monitor
Web Audio API and Real-Time Stream Processing
For implementations that require real-time processing rather than post-meeting batch transcription, the Web Audio API provides a mechanism for the browser-based bot to access the audio stream directly from the DOM. By utilizing an AudioContext and a ScriptProcessorNode or the more modern AudioWorklet, the system can tap into the incoming media stream of the conference call. This audio can then be chunked and sent via WebSockets to the local Whisper inference engine for live transcription.   

Capture Technique	Implementation	Platform Support	Pros/Cons
PulseAudio Sink	System-level virtual device	Linux (Docker)	High reliability; platform independent
Web Audio API	Browser-level stream tapping	Google Meet (Web)	Lower overhead; requires "headful" or specific browser flags
Zoom SDK Raw Data	Direct memory pipe (PCM 16LE)	Zoom (SDK)	Native fidelity; high development cost
Teams Media Bot	.NET Media Library	Teams (Enterprise)	Official support; requires Windows Server
Technical Feasibility for Major Conferencing Platforms
The landscape for self-hosted meeting assistants is complicated by the differing levels of openness provided by Zoom, Google Meet, and Microsoft Teams. While Google Meet is highly accessible via standard web automation, Teams and Zoom require more specialized approaches.   

Google Meet: The Accessibility Paradigm
Google Meet is the most amenable platform for self-hosted development because it runs primarily in the browser without requiring a proprietary thick client for full functionality. The bot can join as a standard participant, and transcription can be achieved either through audio capture or by scraping the DOM for live captions. Scraped captions offer a "low-compute" alternative but lack the raw audio required for high-accuracy local diarization and sentiment analysis.   

Zoom: SDK-Based Raw Data Access
Zoom does not offer a public API that allows a bot to join and record audio directly. Instead, developers must utilize the Zoom Video SDK to build a custom client that acts as a bot. This SDK provides "Raw Data" pipes, which deliver audio as uncompressed PCM 16LE data. While this ensures the highest possible audio quality for transcription, it introduces significant complexity in terms of memory management and cross-platform compatibility, as the SDK is natively compiled for Linux, Windows, or macOS.   

Microsoft Teams: The Enterprise-Hosted Media Bot
Microsoft Teams requires the most complex infrastructure. Real-time audio access for bots is only supported through the Microsoft Graph Real-time Media Platform using an "application-hosted media bot" model. This bot must be built using.NET and hosted on a Windows Server VM, as it relies on the Microsoft.Graph.Communications.Calls.Media library to receive RTP (Real-time Transport Protocol) audio packets. For self-hosted developers on Linux-centric stacks, this often necessitates a hybrid infrastructure where the capture bot runs on Windows while the transcription inference happens on a shared Linux-based GPU cluster.   

Local Hindi-English Transcription using Whisper
The core of the transcription engine for an Indian professional context must be the ability to handle code-switching—the fluid movement between Hindi and English within the same sentence. OpenAI's Whisper model is uniquely suited for this due to its massive multilingual training dataset, yet the "vanilla" models often struggle with the deletions and language identification errors common in "Hinglish".   

Addressing Code-Switching and Indian Accents
Research into Indian CS-ASR (Code-Switching Automatic Speech Recognition) suggests that adapting Whisper with limited data or using specialized prompts can significantly improve results. Fine-tuned models like Whisper-Hindi2Hinglish-Prime have demonstrated substantial accuracy gains by incorporating synthetic code-mixed data and noisy Indian-accented speech during the training process. These models use Devanagari script for Hindi and Latin script for English, ensuring that the resulting transcript is readable and grammatically consistent.   

Model	Variant	Target Task	Performance Metric
Whisper Large V3	Original	Multilingual ASR	High accuracy; slow inference
Whisper Hindi Large-v2	Fine-tuned	Hindi/Accent focused	
6.8 WER on FLEURS test set 

Hinglish-Prime	Fine-tuned	Hindi-English Code-Switch	
~39% improvement over base 

Faster-Whisper	Optimized	Production Inference	
75% smaller; 4x faster 

  
Inference Optimization for Local Hardware
To achieve real-time or near-real-time transcription on local hardware, the meeting assistant should leverage optimized backends. Faster-Whisper utilizes the CTranslate2 engine to provide INT8 or FP16 quantization, which reduces VRAM requirements and increases throughput without a significant loss in accuracy. This allows even a large-v3 model to run on consumer GPUs with 8GB of VRAM.   

For CPU-based transcription or low-resource environments (such as a self-hosted NAS or a Raspberry Pi), whisper.cpp offers the most efficient implementation. By using GGML quantization (e.g., Q4_0 or Q5_1), it is possible to achieve acceptable transcription speeds on modern multi-core CPUs.   

Speedup 
Quantization
​
 ≈ 
Memory 
INT8
​
 
Memory 
FP32
​
 
​
 
Local Speaker Diarization and Identification
Speaker diarization—the process of identifying "who spoke when"—is essential for transforming a wall of text into a structured conversation. In a privacy-first assistant, this must be performed locally using neural architectures that can distinguish between voices even in the presence of noise.   

The Pyannote.audio Pipeline
Pyannote.audio is the leading open-source framework for local speaker diarization. Its pipeline involves three primary neural stages:   

Voice Activity Detection (VAD): Filters out non-speech segments.   

Speaker Change Detection: Identifies the precise moments when one speaker stops and another starts.   

Speaker Embeddings: Generates unique vocal "fingerprints" for each identified segment.   

The system then clusters these embeddings to group segments belonging to the same individual. This process is highly effective but computationally expensive, typically requiring a GPU with at least 6-8GB of VRAM for processing speed exceeding 100x real-time.   

Mapping Labels to Participant Identities
Machine diarization identifies "Speaker 1" and "Speaker 2," but it cannot natively know their names. For a meeting assistant, mapping these to participant names is achieved through a multi-modal approach. One method involves using an audio embedding database of known team members. By comparing the embeddings of a meeting segment to a stored "fingerprint" of a user, the assistant can provide 100% accurate identification for frequent participants.   

For guest participants, the assistant can correlate the diarization timestamps with active speaker notifications captured by the bot's UI monitoring. This logic allows for a refined transcript that reads like a professional script rather than a raw dump of text.   

Local Data Storage and Structured Persistence
The storage of meeting artifacts—transcripts, audio segments, and summaries—must be handled with rigorous security to prevent unauthorized access. A local SQL database (SQLite or PostgreSQL) is recommended for its reliability and ease of backup.   

Transcript and Action Item Schema
The data schema must be designed to support advanced querying, such as searching for specific keywords or filtering by speaker. A structured approach ensures that the meeting assistant can act as a long-term "organizational memory".   

Table	Column	Type	Description
Meetings	id, title, start_time	UUID, TEXT, TIMESTAMP	Basic session metadata
Transcripts	id, meeting_id, speaker_label	UUID, UUID, TEXT	Foreign key to meeting
Segments	start_ts, end_ts, text	FLOAT, FLOAT, TEXT	Individual speech chunks
Action_Items	description, owner, due_date	TEXT, TEXT, DATE	
AI-extracted tasks 

Metadata	participant_emails, platform	JSON, TEXT	Platform-specific info
  
To comply with privacy best practices, the storage layer should implement encryption-at-rest. For PostgreSQL-based self-hosting, this involves configuring SSL/TLS for all local connections and using dedicated read-only users for the AI components to minimize the risk of accidental data modification.   

Semantic Search and Vector Embeddings
Beyond simple SQL storage, the assistant can generate local vector embeddings for transcripts using models like sentence-transformers. These embeddings are stored in a local vector database (such as FAISS or pgvector), enabling semantic search across the entire history of an organization's meetings. This allow a user to ask questions like "When did we last discuss the Mumbai office expansion?" and receive a relevant summary based on context rather than just keyword matching.   

Local Meeting Summarization and Insight Extraction
The final utility of the meeting assistant lies in its ability to condense a 60-minute discussion into a concise summary with clear action items. This task is performed by a local Large Language Model (LLM).   

LLM Orchestration via Ollama and Llama-3
Ollama has become the preferred choice for self-hosted LLM inference due to its simple API and support for high-performance models like Llama-3. For summarization, the Llama-3 8B model offers sufficient reasoning capabilities while being small enough to run on a modern workstation with 16-32GB of RAM or 12GB of VRAM.   

The extraction of action items requires a "two-pass" strategy. First, the model is asked to summarize the discussion points. In the second pass, a strict JSON schema is enforced (often through tools like instructor or local validators) to extract structured tasks, ensuring they can be imported into project management tools like Linear or GitHub Issues via MCP servers.   

Handling Long Context Windows
Meetings often result in transcripts that exceed the 8,192-token context window of standard LLMs. To handle this, the assistant must utilize a "map-reduce" summarization approach. The transcript is broken into chunks (e.g., by agenda item or every 10 minutes), each chunk is summarized individually, and then these summaries are combined into a final comprehensive report. This technique ensures that no critical decisions are lost due to context window limitations.   

Hardware Feasibility and Benchmarking for Production
Running a full-stack local meeting assistant requires substantial hardware resources, particularly if multiple meetings must be processed simultaneously.   

Resource Allocation Benchmarks
The following table outlines the estimated hardware requirements for different deployment scales, assuming a single server is handling both transcription and summarization.

Deployment Scale	Hardware Recommendation	Est. VRAM	Inference Speed
Single User	1x NVIDIA RTX 3060 (12GB)	8-10 GB	5-10x Real-time
Small Team (2-5 concurrent)	1x NVIDIA RTX 4090 (24GB)	20-22 GB	~30x Real-time (Batched)
Enterprise (10+ concurrent)	2x NVIDIA A100 (80GB)	120+ GB	Distributed vLLM pipeline
To optimize these costs, the system can be configured to perform "asynchronous post-processing." While the capture bots must run in real-time, the transcription and summarization tasks can be queued and processed one by one as GPU resources become available. This "delayed-start" model allows a relatively modest server to handle a large number of meetings by spreading the computational load throughout the day.   

CPU vs. GPU Performance for Whisper
While GPUs are highly recommended for the initial heavy lifting, modern CPUs with AVX-512 instructions can provide significant support.

Throughput 
GPU
​
 ≈10×Throughput 
CPU
​
 
However, for a self-hosted assistant running on a high-end workstation (e.g., 24vCORE AVX512), the Whisper large model can still process audio at approximately 1.5-2x real-time. This makes the system feasible even for organizations without extensive GPU infrastructure, provided they are comfortable with a 15-30 minute delay between the end of a meeting and the generation of the final transcript.   

Implementation Roadmap and Strategic Considerations
The technical feasibility of a privacy-first, self-hosted meeting assistant is high, provided the organization is prepared to manage the underlying infrastructure. The most effective implementation follows a tiered approach:

Core Capture Engine: Develop the Google Meet bot first using Playwright and PulseAudio, as it offers the path of least resistance for web-based recording.   

Transcription and Diarization Stack: Deploy a faster-whisper and pyannote.audio pipeline, optimized with fine-tuned Hinglish models for the local linguistic context.   

Automated Orchestration: Build the calendar listener using MCP and Microsoft Graph API to automate the lifecycle of the capture bots.   

Cognitive Persistence: Implement an Ollama-based summarizer and an encrypted local SQLite database for transcript storage and action item management.   

The ultimate success of such a system depends on user consent and transparency. Best practices dictate that the assistant should always provide a visual indicator or a verbal announcement that it is transcribing the meeting to comply with international privacy guidelines and foster trust within the team. By moving away from cloud dependence, organizations can unlock the benefits of AI-enhanced productivity without compromising their most sensitive conversational data.   

