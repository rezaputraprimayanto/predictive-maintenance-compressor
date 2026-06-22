"""
Email notification service using aiosmtplib.
"""

import logging
from datetime import datetime, timedelta
from email.mime.multipart import MIMEMultipart
from email.mime.text import MIMEText
from email.mime.base import MIMEBase
from email import encoders
from pathlib import Path
from typing import Optional, List

import aiosmtplib
from sqlalchemy.orm import Session

from app.core.config import settings
from app.models.models import (
    AnomalyEvent, EmailNotificationLog, EmailRecipient,
    SystemSetting, PdfReport, SensorContribution, AnomalyDiagnosis,
    Equipment,
)

logger = logging.getLogger(__name__)


def _get_setting(db: Session, key: str, default: str = "") -> str:
    setting = db.query(SystemSetting).filter_by(setting_key=key).first()
    return setting.setting_value if setting else default


def _is_email_enabled(db: Session) -> bool:
    return _get_setting(db, "email_notification_enabled", "false").lower() == "true"


def _get_cooldown_minutes(db: Session) -> int:
    return int(_get_setting(db, "email_cooldown_minutes", "30"))


def _is_pdf_attach_enabled(db: Session) -> bool:
    return _get_setting(db, "pdf_attach_to_email", "true").lower() == "true"


async def send_anomaly_alert(event_id: int, db: Session) -> bool:
    """Send anomaly alert email for an event."""
    if not _is_email_enabled(db):
        logger.info("Email notifications disabled. Skipping.")
        return False

    event = db.query(AnomalyEvent).filter_by(id=event_id).first()
    if not event:
        logger.warning(f"Event {event_id} not found.")
        return False

    if event.is_email_sent:
        logger.info(f"Event {event.event_code} already emailed. Skipping.")
        return False

    # Check cooldown
    cooldown_minutes = _get_cooldown_minutes(db)
    last_email = (
        db.query(EmailNotificationLog)
        .filter_by(status="sent")
        .order_by(EmailNotificationLog.sent_at.desc())
        .first()
    )
    if last_email and last_email.sent_at:
        cooldown_end = last_email.sent_at + timedelta(minutes=cooldown_minutes)
        if datetime.utcnow() < cooldown_end:
            logger.info("Email cooldown active. Skipping.")
            return False

    # Get recipients
    recipients = db.query(EmailRecipient).filter_by(is_active=True).all()
    if not recipients:
        logger.warning("No active email recipients configured.")
        return False

    # Build email content
    equipment = db.query(Equipment).filter_by(id=event.equipment_id).first()
    contributions = (
        db.query(SensorContribution)
        .filter_by(anomaly_event_id=event.id)
        .order_by(SensorContribution.contribution_rank)
        .limit(3)
        .all()
    )
    diagnoses = db.query(AnomalyDiagnosis).filter_by(anomaly_event_id=event.id).all()

    subject = "[RADAR Alert] Anomaly Detected on APU Compressor"
    html_body = _build_email_html(event, equipment, contributions, diagnoses)

    # Get PDF attachment
    pdf_path = None
    if _is_pdf_attach_enabled(db):
        pdf_report = (
            db.query(PdfReport)
            .filter_by(anomaly_event_id=event.id)
            .first()
        )
        if pdf_report and Path(pdf_report.file_path).exists():
            pdf_path = pdf_report.file_path

    success_count = 0
    for recipient in recipients:
        log = EmailNotificationLog(
            anomaly_event_id=event.id,
            recipient_email=recipient.recipient_email,
            subject=subject,
            status="pending",
        )
        db.add(log)
        db.flush()

        try:
            await _send_email(
                to_email=recipient.recipient_email,
                subject=subject,
                html_body=html_body,
                pdf_attachment_path=pdf_path,
            )
            log.status = "sent"
            log.sent_at = datetime.utcnow()
            success_count += 1
        except Exception as e:
            log.status = "failed"
            log.error_message = str(e)
            logger.error(f"Failed to send email to {recipient.recipient_email}: {e}")

    if success_count > 0:
        event.is_email_sent = True
        if pdf_path:
            pdf_report = (
                db.query(PdfReport)
                .filter_by(anomaly_event_id=event.id)
                .first()
            )
            if pdf_report:
                pdf_report.is_email_attached = True

    db.commit()
    logger.info(f"Email sent to {success_count}/{len(recipients)} recipients for event {event.event_code}")
    return success_count > 0


async def resend_email(event_id: int, db: Session) -> bool:
    """Force resend email for an event (ignores cooldown and sent flag)."""
    event = db.query(AnomalyEvent).filter_by(id=event_id).first()
    if not event:
        return False

    equipment = db.query(Equipment).filter_by(id=event.equipment_id).first()
    contributions = (
        db.query(SensorContribution)
        .filter_by(anomaly_event_id=event.id)
        .order_by(SensorContribution.contribution_rank)
        .limit(3)
        .all()
    )
    diagnoses = db.query(AnomalyDiagnosis).filter_by(anomaly_event_id=event.id).all()

    subject = "[RADAR Alert] Anomaly Detected on APU Compressor"
    html_body = _build_email_html(event, equipment, contributions, diagnoses)

    recipients = db.query(EmailRecipient).filter_by(is_active=True).all()
    if not recipients:
        return False

    pdf_path = None
    if _is_pdf_attach_enabled(db):
        pdf_report = db.query(PdfReport).filter_by(anomaly_event_id=event.id).first()
        if pdf_report and Path(pdf_report.file_path).exists():
            pdf_path = pdf_report.file_path

    success = False
    for recipient in recipients:
        log = EmailNotificationLog(
            anomaly_event_id=event.id,
            recipient_email=recipient.recipient_email,
            subject=subject,
            status="pending",
        )
        db.add(log)
        db.flush()

        try:
            await _send_email(recipient.recipient_email, subject, html_body, pdf_path)
            log.status = "sent"
            log.sent_at = datetime.utcnow()
            success = True
        except Exception as e:
            log.status = "failed"
            log.error_message = str(e)

    db.commit()
    return success


async def send_test_email(recipient_email: str, db: Session) -> bool:
    """Send a test email to verify SMTP configuration."""
    subject = "[RADAR] Test Email Notification"
    html_body = """
    <div style="font-family: Arial, sans-serif; max-width: 600px; margin: 0 auto;">
        <div style="background: #1a365d; color: white; padding: 20px; text-align: center;">
            <h1 style="margin: 0;">RADAR</h1>
            <p style="margin: 5px 0 0;">Rapid Anomaly Detection & Asset Reliability</p>
        </div>
        <div style="padding: 20px; background: #f7fafc;">
            <h2>Test Email</h2>
            <p>This is a test email from the RADAR system. If you received this, your email configuration is working correctly.</p>
            <p style="color: #718096; font-size: 12px;">Sent at: {time}</p>
        </div>
    </div>
    """.format(time=datetime.utcnow().strftime("%Y-%m-%d %H:%M:%S UTC"))

    try:
        await _send_email(recipient_email, subject, html_body)
        return True
    except Exception as e:
        logger.error(f"Test email failed: {e}")
        return False


async def _send_email(
    to_email: str,
    subject: str,
    html_body: str,
    pdf_attachment_path: Optional[str] = None,
):
    """Send an email via SMTP."""
    msg = MIMEMultipart()
    msg["From"] = settings.SMTP_SENDER
    msg["To"] = to_email
    msg["Subject"] = subject

    msg.attach(MIMEText(html_body, "html"))

    # Attach PDF if provided
    if pdf_attachment_path:
        path = Path(pdf_attachment_path)
        if path.exists():
            with open(path, "rb") as f:
                part = MIMEBase("application", "pdf")
                part.set_payload(f.read())
            encoders.encode_base64(part)
            part.add_header(
                "Content-Disposition",
                f"attachment; filename={path.name}",
            )
            msg.attach(part)

    await aiosmtplib.send(
        msg,
        hostname=settings.SMTP_HOST,
        port=settings.SMTP_PORT,
        username=settings.SMTP_USER if settings.SMTP_USER else None,
        password=settings.SMTP_PASSWORD if settings.SMTP_PASSWORD else None,
        use_tls=settings.SMTP_USE_TLS,
    )


def _build_email_html(event, equipment, contributions, diagnoses) -> str:
    """Build HTML email body for anomaly alert."""
    equip_name = equipment.equipment_name if equipment else "Unknown Equipment"
    equip_code = equipment.equipment_code if equipment else "N/A"

    top_vars = ", ".join([c.sensor_name for c in contributions]) if contributions else "N/A"

    diagnosis_html = ""
    for d in diagnoses:
        diagnosis_html += f"""
        <tr>
            <td style="padding: 8px; border-bottom: 1px solid #e2e8f0;"><strong>Probable Root Cause</strong></td>
            <td style="padding: 8px; border-bottom: 1px solid #e2e8f0;">{d.probable_root_cause}</td>
        </tr>
        <tr>
            <td style="padding: 8px; border-bottom: 1px solid #e2e8f0;"><strong>Recommended Action</strong></td>
            <td style="padding: 8px; border-bottom: 1px solid #e2e8f0;">{d.recommended_action}</td>
        </tr>
        """

    severity_color = {
        "normal": "#48bb78",
        "warning": "#ed8936",
        "anomaly": "#e53e3e",
        "critical": "#9b2c2c",
    }.get(event.severity or "normal", "#718096")

    dashboard_link = f"{settings.FRONTEND_URL}/anomalies/{event.id}"

    return f"""
    <div style="font-family: Arial, sans-serif; max-width: 640px; margin: 0 auto; background: #ffffff;">
        <div style="background: #1a365d; color: white; padding: 24px; text-align: center;">
            <h1 style="margin: 0; font-size: 24px;">RADAR</h1>
            <p style="margin: 4px 0 0; font-size: 13px; opacity: 0.9;">Rapid Anomaly Detection & Asset Reliability</p>
        </div>

        <div style="padding: 24px;">
            <div style="background: #fff5f5; border-left: 4px solid {severity_color}; padding: 16px; margin-bottom: 20px;">
                <h2 style="margin: 0 0 8px; color: #2d3748;">Anomaly Detected</h2>
                <p style="margin: 0; color: #4a5568;">Event Code: <strong>{event.event_code}</strong></p>
            </div>

            <table style="width: 100%; border-collapse: collapse; margin-bottom: 20px;">
                <tr>
                    <td style="padding: 8px; border-bottom: 1px solid #e2e8f0; width: 40%;"><strong>Equipment</strong></td>
                    <td style="padding: 8px; border-bottom: 1px solid #e2e8f0;">{equip_name} ({equip_code})</td>
                </tr>
                <tr>
                    <td style="padding: 8px; border-bottom: 1px solid #e2e8f0;"><strong>Detection Time</strong></td>
                    <td style="padding: 8px; border-bottom: 1px solid #e2e8f0;">{event.start_time}</td>
                </tr>
                <tr>
                    <td style="padding: 8px; border-bottom: 1px solid #e2e8f0;"><strong>Anomaly Ratio</strong></td>
                    <td style="padding: 8px; border-bottom: 1px solid #e2e8f0;">{event.max_anomaly_ratio:.2f}%</td>
                </tr>
                <tr>
                    <td style="padding: 8px; border-bottom: 1px solid #e2e8f0;"><strong>Severity</strong></td>
                    <td style="padding: 8px; border-bottom: 1px solid #e2e8f0;">
                        <span style="background: {severity_color}; color: white; padding: 2px 8px; border-radius: 4px; font-size: 12px;">
                            {(event.severity or 'N/A').upper()}
                        </span>
                    </td>
                </tr>
                <tr>
                    <td style="padding: 8px; border-bottom: 1px solid #e2e8f0;"><strong>Top Variables</strong></td>
                    <td style="padding: 8px; border-bottom: 1px solid #e2e8f0;">{top_vars}</td>
                </tr>
                {diagnosis_html}
            </table>

            <div style="text-align: center; margin-top: 24px;">
                <a href="{dashboard_link}"
                   style="display: inline-block; background: #3182ce; color: white; padding: 12px 24px;
                          text-decoration: none; border-radius: 6px; font-weight: bold;">
                    View in Dashboard
                </a>
            </div>
        </div>

        <div style="background: #f7fafc; padding: 16px; text-align: center; font-size: 12px; color: #a0aec0;">
            RADAR - Predictive Maintenance Monitoring System
        </div>
    </div>
    """
