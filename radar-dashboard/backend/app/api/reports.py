"""
Reports API endpoints.
"""

from pathlib import Path
from fastapi import APIRouter, Depends, HTTPException
from fastapi.responses import FileResponse
from sqlalchemy.orm import Session
from sqlalchemy import desc

from app.db.database import get_db
from app.models.models import PdfReport, AnomalyEvent
from app.schemas.schemas import ReportOut, ReportListResponse, MessageResponse
from app.services.pdf_service import generate_report

router = APIRouter(prefix="/api/reports", tags=["Reports"])


@router.get("", response_model=ReportListResponse)
def list_reports(db: Session = Depends(get_db)):
    """List all PDF reports."""
    reports = (
        db.query(PdfReport)
        .order_by(desc(PdfReport.generated_at))
        .all()
    )

    data = [
        ReportOut(
            id=r.id,
            anomaly_event_id=r.anomaly_event_id,
            report_code=r.report_code,
            file_path=r.file_path,
            generated_at=r.generated_at.isoformat() if r.generated_at else None,
            is_email_attached=r.is_email_attached,
        )
        for r in reports
    ]

    return ReportListResponse(data=data, total=len(data))


@router.get("/{report_id}/download")
def download_report(report_id: int, db: Session = Depends(get_db)):
    """Download a PDF report file."""
    report = db.query(PdfReport).filter_by(id=report_id).first()
    if not report:
        raise HTTPException(status_code=404, detail="Report not found")

    file_path = Path(report.file_path)
    if not file_path.exists():
        raise HTTPException(status_code=404, detail="Report file not found on disk")

    return FileResponse(
        path=str(file_path),
        filename=file_path.name,
        media_type="application/pdf",
    )


@router.post("/generate/{anomaly_event_id}", response_model=MessageResponse)
def generate_anomaly_report(anomaly_event_id: int, db: Session = Depends(get_db)):
    """Generate or regenerate a PDF report for an anomaly event."""
    event = db.query(AnomalyEvent).filter_by(id=anomaly_event_id).first()
    if not event:
        raise HTTPException(status_code=404, detail="Anomaly event not found")

    report = generate_report(anomaly_event_id, db)
    if report:
        return MessageResponse(success=True, message=f"Report generated: {report.report_code}")
    return MessageResponse(success=False, message="Failed to generate report")
