"""
Email router — send meeting notes to attendees.
"""

from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import selectinload

from app.db.database import get_db
from app.db.models import Meeting, EmailLog, EmailStatus
from app.schemas import SendEmailsRequest, EmailLogResponse

router = APIRouter()


@router.post("/send", response_model=list[EmailLogResponse])
async def send_meeting_emails(
    body: SendEmailsRequest,
    db: AsyncSession = Depends(get_db),
):
    """Send meeting notes to all attendees via email.

    In Phase 2, this will:
    1. Load the meeting, notes, and attendees
    2. Render email template with summary + action items
    3. Send via SMTP to each attendee
    4. Log the result
    """
    result = await db.execute(
        select(Meeting)
        .options(
            selectinload(Meeting.notes),
            selectinload(Meeting.attendees),
        )
        .where(Meeting.id == body.meeting_id)
    )
    meeting = result.scalar_one_or_none()
    if not meeting:
        raise HTTPException(status_code=404, detail="Meeting not found")
    if not meeting.notes:
        raise HTTPException(status_code=400, detail="No notes available yet")
    if not meeting.attendees:
        raise HTTPException(status_code=400, detail="No attendees added to this meeting")

    # TODO: Phase 2 — actual email sending via SMTP
    email_logs = []
    for attendee in meeting.attendees:
        if not attendee.email:
            continue

        log = EmailLog(
            meeting_id=meeting.id,
            attendee_id=attendee.id,
            status=EmailStatus.PENDING,
            subject=body.subject_override or f"Meeting Notes: {meeting.title or 'Untitled Meeting'}",
            body_preview=meeting.notes.summary[:200] if meeting.notes.summary else "",
        )
        db.add(log)
        email_logs.append(log)

    await db.flush()
    for log in email_logs:
        await db.refresh(log)

    return email_logs


@router.get("/logs/{meeting_id}", response_model=list[EmailLogResponse])
async def get_email_logs(meeting_id: str, db: AsyncSession = Depends(get_db)):
    """Get email send logs for a meeting."""
    result = await db.execute(
        select(EmailLog).where(EmailLog.meeting_id == meeting_id)
    )
    return result.scalars().all()
