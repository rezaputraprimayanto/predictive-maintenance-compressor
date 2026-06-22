"""
PDF report generation service using ReportLab.
"""

import logging
from datetime import datetime
from pathlib import Path
from typing import Optional

from reportlab.lib import colors
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
from reportlab.lib.units import mm
from reportlab.platypus import (
    SimpleDocTemplate, Paragraph, Spacer, Table, TableStyle,
    HRFlowable
)
from sqlalchemy.orm import Session

from app.core.config import settings
from app.models.models import (
    AnomalyEvent, SensorContribution, AnomalyDiagnosis,
    PdfReport, SensorReading, Equipment,
)

logger = logging.getLogger(__name__)


def generate_report(event_id: int, db: Session) -> Optional[PdfReport]:
    """Generate a PDF report for an anomaly event."""
    event = db.query(AnomalyEvent).filter_by(id=event_id).first()
    if not event:
        logger.warning(f"Event {event_id} not found for PDF generation.")
        return None

    equipment = db.query(Equipment).filter_by(id=event.equipment_id).first()
    contributions = (
        db.query(SensorContribution)
        .filter_by(anomaly_event_id=event.id)
        .order_by(SensorContribution.contribution_rank)
        .all()
    )
    diagnoses = (
        db.query(AnomalyDiagnosis)
        .filter_by(anomaly_event_id=event.id)
        .all()
    )

    # Get sensor snapshot (latest reading at event time)
    sensor_reading = (
        db.query(SensorReading)
        .filter(
            SensorReading.equipment_id == event.equipment_id,
            SensorReading.timestamp <= event.end_time if event.end_time else True,
        )
        .order_by(SensorReading.timestamp.desc())
        .first()
    )

    # File path
    reports_dir = settings.get_reports_dir()
    filename = f"RADAR_Anomaly_Report_{event.event_code}.pdf"
    file_path = reports_dir / filename

    try:
        _build_pdf(
            file_path, event, equipment, contributions,
            diagnoses, sensor_reading
        )

        # Save report record
        report_code = f"RPT-{event.event_code}"
        existing = db.query(PdfReport).filter_by(report_code=report_code).first()
        if existing:
            existing.generated_at = datetime.utcnow()
            existing.file_path = str(file_path)
            db.commit()
            db.refresh(existing)
            report = existing
        else:
            report = PdfReport(
                anomaly_event_id=event.id,
                report_code=report_code,
                file_path=str(file_path),
                generated_at=datetime.utcnow(),
                is_email_attached=False,
            )
            db.add(report)

        event.is_pdf_generated = True
        db.commit()
        db.refresh(report)

        logger.info(f"PDF report generated: {filename}")
        return report

    except Exception as e:
        logger.error(f"Failed to generate PDF report: {e}")
        return None


def _build_pdf(
    file_path: Path,
    event: AnomalyEvent,
    equipment,
    contributions,
    diagnoses,
    sensor_reading
):
    """Build the PDF document."""
    doc = SimpleDocTemplate(
        str(file_path),
        pagesize=A4,
        rightMargin=20 * mm,
        leftMargin=20 * mm,
        topMargin=20 * mm,
        bottomMargin=20 * mm,
    )

    styles = getSampleStyleSheet()
    title_style = ParagraphStyle(
        "CustomTitle",
        parent=styles["Title"],
        fontSize=18,
        spaceAfter=6,
        textColor=colors.HexColor("#1a365d"),
    )
    heading_style = ParagraphStyle(
        "CustomHeading",
        parent=styles["Heading2"],
        fontSize=13,
        spaceAfter=6,
        spaceBefore=12,
        textColor=colors.HexColor("#2d3748"),
    )
    body_style = styles["Normal"]
    body_style.fontSize = 10
    body_style.leading = 14

    elements = []

    # Title
    elements.append(Paragraph("RADAR Anomaly Report", title_style))
    elements.append(Paragraph("Rapid Anomaly Detection & Asset Reliability", body_style))
    elements.append(Spacer(1, 4 * mm))
    elements.append(HRFlowable(width="100%", thickness=1, color=colors.HexColor("#3182ce")))
    elements.append(Spacer(1, 6 * mm))

    # Event Information
    elements.append(Paragraph("Event Information", heading_style))
    event_data = [
        ["Event Code", event.event_code],
        ["Severity", (event.severity or "N/A").upper()],
        ["Status", event.status],
        ["Start Time", str(event.start_time) if event.start_time else "N/A"],
        ["End Time", str(event.end_time) if event.end_time else "N/A"],
        ["Peak Time", str(event.peak_time) if event.peak_time else "N/A"],
        ["Max Anomaly Ratio", f"{event.max_anomaly_ratio:.2f}%" if event.max_anomaly_ratio else "N/A"],
        ["Mean Anomaly Ratio", f"{event.mean_anomaly_ratio:.2f}%" if event.mean_anomaly_ratio else "N/A"],
        ["Max Reconstruction Error", f"{event.max_reconstruction_error:.2f}" if event.max_reconstruction_error else "N/A"],
    ]
    elements.append(_make_table(event_data))
    elements.append(Spacer(1, 4 * mm))

    # Equipment Information
    elements.append(Paragraph("Equipment Information", heading_style))
    if equipment:
        eq_data = [
            ["Equipment Code", equipment.equipment_code],
            ["Equipment Name", equipment.equipment_name],
            ["Type", equipment.equipment_type],
            ["Location", equipment.location or "N/A"],
        ]
        elements.append(_make_table(eq_data))
    elements.append(Spacer(1, 4 * mm))

    # Sensor Snapshot
    if sensor_reading:
        elements.append(Paragraph("Sensor Snapshot", heading_style))
        sensor_data = [
            ["Sensor", "Value"],
            ["TP2", f"{sensor_reading.TP2:.4f}" if sensor_reading.TP2 is not None else "N/A"],
            ["TP3", f"{sensor_reading.TP3:.4f}" if sensor_reading.TP3 is not None else "N/A"],
            ["H1", f"{sensor_reading.H1:.4f}" if sensor_reading.H1 is not None else "N/A"],
            ["DV_pressure", f"{sensor_reading.DV_pressure:.4f}" if sensor_reading.DV_pressure is not None else "N/A"],
            ["Reservoirs", f"{sensor_reading.Reservoirs:.4f}" if sensor_reading.Reservoirs is not None else "N/A"],
            ["Oil_temperature", f"{sensor_reading.Oil_temperature:.4f}" if sensor_reading.Oil_temperature is not None else "N/A"],
            ["Motor_current", f"{sensor_reading.Motor_current:.4f}" if sensor_reading.Motor_current is not None else "N/A"],
        ]
        elements.append(_make_table(sensor_data, has_header=True))
        elements.append(Spacer(1, 4 * mm))

    # Top Contributing Variables
    if contributions:
        elements.append(Paragraph("Top Contributing Variables", heading_style))
        contrib_data = [["Rank", "Sensor", "Contribution Score"]]
        for c in contributions:
            contrib_data.append([
                str(c.contribution_rank),
                c.sensor_name,
                f"{c.contribution_score:.4f}",
            ])
        elements.append(_make_table(contrib_data, has_header=True))
        elements.append(Spacer(1, 4 * mm))

    # Diagnosis
    if diagnoses:
        elements.append(Paragraph("Root Cause Analysis", heading_style))
        for d in diagnoses:
            elements.append(Paragraph(f"<b>Probable Root Cause:</b> {d.probable_root_cause}", body_style))
            elements.append(Spacer(1, 2 * mm))
            elements.append(Paragraph(f"<b>Recommended Action:</b> {d.recommended_action}", body_style))
            if d.confidence_level:
                elements.append(Paragraph(f"<b>Confidence:</b> {d.confidence_level:.0%}", body_style))
            elements.append(Spacer(1, 3 * mm))

    # Footer
    elements.append(Spacer(1, 8 * mm))
    elements.append(HRFlowable(width="100%", thickness=0.5, color=colors.grey))
    elements.append(Spacer(1, 2 * mm))
    footer_style = ParagraphStyle("Footer", parent=body_style, fontSize=8, textColor=colors.grey)
    elements.append(Paragraph(
        f"Generated by RADAR System on {datetime.utcnow().strftime('%Y-%m-%d %H:%M:%S UTC')}",
        footer_style,
    ))

    doc.build(elements)


def _make_table(data, has_header=False):
    """Create a styled ReportLab table."""
    col_widths = [50 * mm, 110 * mm] if len(data[0]) == 2 else None
    if len(data[0]) == 3:
        col_widths = [20 * mm, 60 * mm, 80 * mm]

    table = Table(data, colWidths=col_widths)

    style_commands = [
        ("BACKGROUND", (0, 0), (-1, 0), colors.HexColor("#edf2f7")),
        ("TEXTCOLOR", (0, 0), (-1, -1), colors.HexColor("#2d3748")),
        ("FONTSIZE", (0, 0), (-1, -1), 9),
        ("BOTTOMPADDING", (0, 0), (-1, -1), 6),
        ("TOPPADDING", (0, 0), (-1, -1), 6),
        ("LEFTPADDING", (0, 0), (-1, -1), 8),
        ("GRID", (0, 0), (-1, -1), 0.5, colors.HexColor("#e2e8f0")),
        ("VALIGN", (0, 0), (-1, -1), "TOP"),
    ]

    if has_header:
        style_commands.extend([
            ("BACKGROUND", (0, 0), (-1, 0), colors.HexColor("#3182ce")),
            ("TEXTCOLOR", (0, 0), (-1, 0), colors.white),
            ("FONTNAME", (0, 0), (-1, 0), "Helvetica-Bold"),
        ])
    else:
        style_commands.extend([
            ("FONTNAME", (0, 0), (0, -1), "Helvetica-Bold"),
        ])

    table.setStyle(TableStyle(style_commands))
    return table
