"""
Meetings router — CRUD operations for meetings.
"""

import re

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy import select, func
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import selectinload

from app.db.database import get_db
from app.db.models import Meeting, PlatformType, MeetingStatus
from app.schemas import (
    MeetingCreate,
    MeetingResponse,
    MeetingListResponse,
    MeetingNotesResponse,
    TranscriptResponse,
    AttendeeCreate,
    AttendeeResponse,
)
from app.db.models import Attendee

router = APIRouter()


def detect_platform(link: str) -> PlatformType:
    """Detect meeting platform from the link URL."""
    link_lower = link.lower()
    if "zoom.us" in link_lower or "zoom.com" in link_lower:
        return PlatformType.ZOOM
    elif "meet.google.com" in link_lower:
        return PlatformType.GOOGLE_MEET
    elif "teams.microsoft.com" in link_lower or "teams.live.com" in link_lower:
        return PlatformType.TEAMS
    else:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Unsupported meeting link. Please provide a Zoom, Google Meet, or Microsoft Teams link.",
        )


@router.post("", response_model=MeetingResponse, status_code=status.HTTP_201_CREATED)
async def create_meeting(body: MeetingCreate, db: AsyncSession = Depends(get_db)):
    """Submit a meeting link for the bot to join."""
    platform = detect_platform(body.meeting_link)

    meeting = Meeting(
        platform=platform,
        meeting_link=body.meeting_link,
        title=body.title,
        status=MeetingStatus.PENDING,
    )
    db.add(meeting)
    await db.flush()
    await db.refresh(meeting)
    return meeting


@router.get("", response_model=MeetingListResponse)
async def list_meetings(
    skip: int = 0,
    limit: int = 20,
    db: AsyncSession = Depends(get_db),
):
    """List all meetings, newest first."""
    count_result = await db.execute(select(func.count(Meeting.id)))
    total = count_result.scalar_one()

    result = await db.execute(
        select(Meeting)
        .order_by(Meeting.created_at.desc())
        .offset(skip)
        .limit(limit)
    )
    meetings = result.scalars().all()

    return MeetingListResponse(meetings=meetings, total=total)


@router.get("/{meeting_id}", response_model=MeetingResponse)
async def get_meeting(meeting_id: str, db: AsyncSession = Depends(get_db)):
    """Get a single meeting by ID."""
    result = await db.execute(select(Meeting).where(Meeting.id == meeting_id))
    meeting = result.scalar_one_or_none()
    if not meeting:
        raise HTTPException(status_code=404, detail="Meeting not found")
    return meeting


@router.get("/{meeting_id}/transcript", response_model=TranscriptResponse)
async def get_transcript(meeting_id: str, db: AsyncSession = Depends(get_db)):
    """Get the transcript for a meeting."""
    result = await db.execute(
        select(Meeting)
        .options(selectinload(Meeting.transcript))
        .where(Meeting.id == meeting_id)
    )
    meeting = result.scalar_one_or_none()
    if not meeting:
        raise HTTPException(status_code=404, detail="Meeting not found")
    if not meeting.transcript:
        raise HTTPException(status_code=404, detail="Transcript not yet available")
    return meeting.transcript


@router.get("/{meeting_id}/notes", response_model=MeetingNotesResponse)
async def get_notes(meeting_id: str, db: AsyncSession = Depends(get_db)):
    """Get the structured notes for a meeting."""
    result = await db.execute(
        select(Meeting)
        .options(selectinload(Meeting.notes))
        .where(Meeting.id == meeting_id)
    )
    meeting = result.scalar_one_or_none()
    if not meeting:
        raise HTTPException(status_code=404, detail="Meeting not found")
    if not meeting.notes:
        raise HTTPException(status_code=404, detail="Notes not yet available")
    return meeting.notes


@router.post("/{meeting_id}/attendees", response_model=AttendeeResponse, status_code=201)
async def add_attendee(
    meeting_id: str,
    body: AttendeeCreate,
    db: AsyncSession = Depends(get_db),
):
    """Add an attendee to a meeting."""
    result = await db.execute(select(Meeting).where(Meeting.id == meeting_id))
    meeting = result.scalar_one_or_none()
    if not meeting:
        raise HTTPException(status_code=404, detail="Meeting not found")

    attendee = Attendee(
        meeting_id=meeting_id,
        name=body.name,
        email=body.email,
        role=body.role,
    )
    db.add(attendee)
    await db.flush()
    await db.refresh(attendee)
    return attendee


@router.get("/{meeting_id}/attendees", response_model=list[AttendeeResponse])
async def list_attendees(meeting_id: str, db: AsyncSession = Depends(get_db)):
    """List attendees for a meeting."""
    result = await db.execute(
        select(Attendee).where(Attendee.meeting_id == meeting_id)
    )
    return result.scalars().all()
