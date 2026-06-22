"""
Email notification API endpoints.
"""

import asyncio
from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session
from sqlalchemy import desc

from app.db.database import get_db
from app.models.models import EmailNotificationLog, AnomalyEvent
from app.schemas.schemas import (
    EmailLogOut, EmailLogListResponse,
    EmailTestRequest, EmailActionResponse,
)
from app.services.email_service import resend_email, send_test_email

router = APIRouter(prefix="/api/email", tags=["Email"])


@router.get("/logs", response_model=EmailLogListResponse)
def get_email_logs(db: Session = Depends(get_db)):
    """Get email notification logs."""
    logs = (
        db.query(EmailNotificationLog)
        .order_by(desc(EmailNotificationLog.created_at))
        .limit(200)
        .all()
    )

    data = [
        EmailLogOut(
            id=l.id,
            anomaly_event_id=l.anomaly_event_id,
            recipient_email=l.recipient_email,
            subject=l.subject,
            status=l.status,
            sent_at=l.sent_at.isoformat() if l.sent_at else None,
            error_message=l.error_message,
            created_at=l.created_at.isoformat() if l.created_at else None,
        )
        for l in logs
    ]

    return EmailLogListResponse(data=data, total=len(data))


@router.post("/resend/{anomaly_event_id}", response_model=EmailActionResponse)
async def resend_anomaly_email(anomaly_event_id: int, db: Session = Depends(get_db)):
    """Resend email notification for an anomaly event."""
    event = db.query(AnomalyEvent).filter_by(id=anomaly_event_id).first()
    if not event:
        raise HTTPException(status_code=404, detail="Anomaly event not found")

    success = await resend_email(anomaly_event_id, db)
    if success:
        return EmailActionResponse(success=True, message="Email resent successfully.")
    return EmailActionResponse(success=False, message="Failed to resend email. Check SMTP configuration and recipients.")


@router.post("/test", response_model=EmailActionResponse)
async def test_email(request: EmailTestRequest, db: Session = Depends(get_db)):
    """Send a test email to verify SMTP settings."""
    success = await send_test_email(request.recipient_email, db)
    if success:
        return EmailActionResponse(success=True, message=f"Test email sent to {request.recipient_email}")
    return EmailActionResponse(success=False, message="Failed to send test email. Check SMTP configuration.")
