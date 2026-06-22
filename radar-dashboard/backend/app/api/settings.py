"""
Settings API endpoints.
"""

from datetime import datetime
from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from app.db.database import get_db
from app.models.models import (
    SystemSetting, Division, EmailRecipient,
)
from app.schemas.schemas import (
    SettingsResponse, SettingsUpdate, SettingItem,
    DivisionOut, EmailRecipientOut, MessageResponse,
)

router = APIRouter(prefix="/api/settings", tags=["Settings"])


@router.get("", response_model=SettingsResponse)
def get_settings(db: Session = Depends(get_db)):
    """Get all system settings, divisions, and email recipients."""
    settings_list = db.query(SystemSetting).all()
    divisions = db.query(Division).all()
    recipients = db.query(EmailRecipient).all()

    return SettingsResponse(
        settings=[
            SettingItem(
                setting_key=s.setting_key,
                setting_value=s.setting_value,
                setting_type=s.setting_type,
                description=s.description,
            )
            for s in settings_list
        ],
        divisions=[
            DivisionOut(
                id=d.id,
                division_name=d.division_name,
                description=d.description,
                is_active=d.is_active,
            )
            for d in divisions
        ],
        email_recipients=[
            EmailRecipientOut(
                id=r.id,
                division_id=r.division_id,
                recipient_name=r.recipient_name,
                recipient_email=r.recipient_email,
                is_active=r.is_active,
            )
            for r in recipients
        ],
    )


@router.put("", response_model=MessageResponse)
def update_settings(update: SettingsUpdate, db: Session = Depends(get_db)):
    """Update system settings and email recipients."""
    if update.settings:
        for item in update.settings:
            setting = db.query(SystemSetting).filter_by(setting_key=item.setting_key).first()
            if setting:
                setting.setting_value = item.setting_value
                setting.updated_at = datetime.utcnow()
            else:
                new_setting = SystemSetting(
                    setting_key=item.setting_key,
                    setting_value=item.setting_value,
                    setting_type=item.setting_type,
                    description=item.description,
                )
                db.add(new_setting)

        # Sync simulation speed multiplier if updated
        speed_item = next((x for x in update.settings if x.setting_key == "simulation_speed_multiplier"), None)
        if speed_item:
            from app.models.models import SimulationState
            sim_state = db.query(SimulationState).first()
            if sim_state:
                try:
                    sim_state.speed_multiplier = float(speed_item.setting_value)
                except ValueError:
                    pass

    if update.email_recipients is not None:
        for rec_data in update.email_recipients:
            if "id" in rec_data and rec_data["id"]:
                # Update existing
                recipient = db.query(EmailRecipient).filter_by(id=rec_data["id"]).first()
                if recipient:
                    if "recipient_name" in rec_data:
                        recipient.recipient_name = rec_data["recipient_name"]
                    if "recipient_email" in rec_data:
                        recipient.recipient_email = rec_data["recipient_email"]
                    if "division_id" in rec_data:
                        recipient.division_id = rec_data["division_id"]
                    if "is_active" in rec_data:
                        recipient.is_active = rec_data["is_active"]
                    if rec_data.get("_delete"):
                        db.delete(recipient)
            else:
                # Create new
                new_rec = EmailRecipient(
                    division_id=rec_data.get("division_id"),
                    recipient_name=rec_data.get("recipient_name", ""),
                    recipient_email=rec_data.get("recipient_email", ""),
                    is_active=rec_data.get("is_active", True),
                )
                db.add(new_rec)

    db.commit()
    return MessageResponse(success=True, message="Settings updated successfully.")
