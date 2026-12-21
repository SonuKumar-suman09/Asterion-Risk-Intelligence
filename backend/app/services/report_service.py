"""PDF and JSON risk intelligence report generation."""

from __future__ import annotations

import io
from datetime import datetime, timezone
from typing import Any

from reportlab.lib.pagesizes import letter
from reportlab.pdfgen import canvas
from sqlalchemy.orm import Session

from app.models.entities import User
from app.services.analytics_service import compute_overview_analytics


def generate_overview_pdf(db: Session, *, user: User) -> bytes:
    """Render an executive risk summary PDF from live PostgreSQL analytics."""
    overview = compute_overview_analytics(db, user=user)
    buf = io.BytesIO()
    pdf = canvas.Canvas(buf, pagesize=letter)
    width, height = letter

    y = height - 54
    pdf.setFont("Helvetica-Bold", 16)
    pdf.drawString(50, y, "ASTERION – Risk Intelligence Executive Report")
    y -= 20

    pdf.setFont("Helvetica", 9)
    pdf.drawString(
        50,
        y,
        f"Generated: {datetime.now(timezone.utc).strftime('%Y-%m-%d %H:%M UTC')} | "
        f"Requested by: {user.email} ({user.role})",
    )
    y -= 28

    pdf.setFont("Helvetica-Bold", 12)
    pdf.drawString(50, y, "Portfolio Summary")
    y -= 18

    pdf.setFont("Helvetica", 10)
    avg_prob = overview["avg_predicted_default_probability"]
    ver_rate = overview["verified_default_rate"]
    lines = [
        f"Total Applications Analysed: {overview['total_applications']}",
        f"High Risk: {overview['high_risk_count']} | "
        f"Medium Risk: {overview['medium_risk_count']} | "
        f"Low Risk: {overview['low_risk_count']}",
        f"Average Predicted Default Probability: "
        f"{f'{avg_prob * 100:.2f}%' if avg_prob is not None else 'N/A'}",
        f"Verified Default Rate ({overview['verified_outcome_count']} labels): "
        f"{f'{ver_rate * 100:.2f}%' if ver_rate is not None else 'N/A'}",
    ]
    for line in lines:
        pdf.drawString(60, y, line)
        y -= 16

    y -= 10
    pdf.setFont("Helvetica-Bold", 12)
    pdf.drawString(50, y, "Active ML Model")
    y -= 18

    pdf.setFont("Helvetica", 10)
    am = overview.get("active_model")
    if am:
        pdf.drawString(
            60,
            y,
            f"{am['model_name']} ({am['version']}) | "
            f"ROC-AUC: {am['roc_auc']} | PR-AUC: {am['pr_auc']} | "
            f"F1: {am['f1_score']} | Brier: {am['brier_score']}",
        )
    else:
        pdf.drawString(60, y, "No active model registered.")
    y -= 28

    pdf.setFont("Helvetica-Oblique", 8)
    pdf.drawString(
        50,
        y,
        "Disclaimer: Predicted probabilities are statistical model estimates, not guaranteed financial outcomes.",
    )

    pdf.showPage()
    pdf.save()
    return buf.getvalue()
