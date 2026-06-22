"""
Rule-based diagnosis service.
"""

import logging
from typing import List, Optional
from sqlalchemy.orm import Session
from app.models.models import RootCauseRule, AnomalyDiagnosis

logger = logging.getLogger(__name__)


def diagnose_event(
    event_id: int,
    top_variables: List[str],
    db: Session
) -> List[AnomalyDiagnosis]:
    """Run rule-based diagnosis on an anomaly event."""
    if not top_variables:
        return []

    rules = db.query(RootCauseRule).filter_by(is_active=True).all()
    if not rules:
        return []

    top_3 = set(top_variables[:3])
    top_1 = top_variables[0] if top_variables else None

    matched_diagnoses = []

    for rule in rules:
        if rule.rule_code == "RULE-DEFAULT":
            continue

        matched = False

        # RULE-001: TP2 and DV_pressure
        if rule.rule_code == "RULE-001":
            if "TP2" in top_3 and "DV_pressure" in top_3:
                matched = True

        # RULE-002: TP3 and Reservoirs
        elif rule.rule_code == "RULE-002":
            if "TP3" in top_3 and "Reservoirs" in top_3:
                matched = True

        # RULE-003: Motor_current and TP2
        elif rule.rule_code == "RULE-003":
            if "Motor_current" in top_3 and "TP2" in top_3:
                matched = True

        # RULE-004: Oil_temperature and Motor_current
        elif rule.rule_code == "RULE-004":
            if "Oil_temperature" in top_3 and "Motor_current" in top_3:
                matched = True

        # RULE-005: TP2, TP3, and H1
        elif rule.rule_code == "RULE-005":
            if "TP2" in top_3 and "TP3" in top_3 and "H1" in top_3:
                matched = True

        # RULE-006: DV_pressure is dominant
        elif rule.rule_code == "RULE-006":
            if top_1 == "DV_pressure":
                matched = True

        if matched:
            # Calculate confidence based on how many top variables match
            confidence = 0.7
            if rule.rule_code in ("RULE-005",):
                confidence = 0.85  # 3-variable match
            elif top_1 in rule.condition_description:
                confidence = 0.80

            diagnosis = AnomalyDiagnosis(
                anomaly_event_id=event_id,
                rule_id=rule.id,
                probable_root_cause=rule.probable_root_cause,
                recommended_action=rule.recommended_action,
                confidence_level=confidence,
            )
            db.add(diagnosis)
            matched_diagnoses.append(diagnosis)

    # If no rules matched, use default
    if not matched_diagnoses:
        default_rule = (
            db.query(RootCauseRule)
            .filter_by(rule_code="RULE-DEFAULT", is_active=True)
            .first()
        )
        if default_rule:
            diagnosis = AnomalyDiagnosis(
                anomaly_event_id=event_id,
                rule_id=default_rule.id,
                probable_root_cause=default_rule.probable_root_cause,
                recommended_action=default_rule.recommended_action,
                confidence_level=0.5,
            )
            db.add(diagnosis)
            matched_diagnoses.append(diagnosis)

    db.commit()
    logger.info(f"Diagnosis for event {event_id}: {len(matched_diagnoses)} rule(s) matched")
    return matched_diagnoses
