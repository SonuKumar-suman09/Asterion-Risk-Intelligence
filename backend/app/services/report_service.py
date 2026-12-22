"""PDF executive risk intelligence report generation using ReportLab Platypus."""

from __future__ import annotations

import io
from datetime import date, datetime, timezone
from typing import Any

from reportlab.graphics.charts.barcharts import VerticalBarChart
from reportlab.graphics.shapes import Drawing
from reportlab.lib import colors
from reportlab.lib.pagesizes import letter
from reportlab.lib.styles import ParagraphStyle, getSampleStyleSheet
from reportlab.lib.units import inch
from reportlab.platypus import (
    Paragraph,
    SimpleDocTemplate,
    Spacer,
    Table,
    TableStyle,
)
from sqlalchemy.orm import Session

from app.models.entities import User
from app.services.analytics_service import compute_overview_analytics

NAVY = colors.HexColor("#0B1120")
SLATE = colors.HexColor("#1E293B")
TEAL = colors.HexColor("#0F766E")
MUTED = colors.HexColor("#475569")
LIGHT_BG = colors.HexColor("#F8FAFC")


def _draw_page_chrome(canvas: Any, doc: Any) -> None:
    canvas.saveState()
    canvas.setFont("Helvetica", 8)
    canvas.setFillColor(MUTED)
    canvas.drawString(
        doc.leftMargin,
        0.45 * inch,
        "ASTERION Risk Intelligence — Confidential Governance Report",
    )
    canvas.drawRightString(
        letter[0] - doc.rightMargin,
        0.45 * inch,
        f"Page {doc.page}",
    )
    canvas.restoreState()


def generate_overview_pdf(
    db: Session,
    *,
    user: User,
    date_from: date | None = None,
    date_to: date | None = None,
    risk_category: str | None = None,
) -> bytes:
    """Render a multi-page executive risk summary PDF from live PostgreSQL analytics."""
    overview = compute_overview_analytics(
        db,
        user=user,
        date_from=date_from,
        date_to=date_to,
        risk_category=risk_category,
    )

    buf = io.BytesIO()
    doc = SimpleDocTemplate(
        buf,
        pagesize=letter,
        leftMargin=0.65 * inch,
        rightMargin=0.65 * inch,
        topMargin=0.65 * inch,
        bottomMargin=0.75 * inch,
        title="ASTERION Executive Risk Summary",
    )

    styles = getSampleStyleSheet()
    title_style = ParagraphStyle(
        "AsterionTitle",
        parent=styles["Heading1"],
        fontName="Helvetica-Bold",
        fontSize=18,
        textColor=colors.white,
        spaceAfter=4,
    )
    subtitle_style = ParagraphStyle(
        "AsterionSubtitle",
        parent=styles["Normal"],
        fontName="Helvetica",
        fontSize=9,
        textColor=colors.HexColor("#CBD5E1"),
    )
    h2_style = ParagraphStyle(
        "AsterionH2",
        parent=styles["Heading2"],
        fontName="Helvetica-Bold",
        fontSize=12,
        textColor=NAVY,
        spaceBefore=12,
        spaceAfter=6,
    )
    body_style = ParagraphStyle(
        "AsterionBody",
        parent=styles["Normal"],
        fontName="Helvetica",
        fontSize=9.5,
        leading=13,
        textColor=SLATE,
    )

    generated_at = datetime.now(timezone.utc).strftime("%Y-%m-%d %H:%M UTC")
    period_label = (
        f"{date_from.isoformat() if date_from else 'Inception'} to "
        f"{date_to.isoformat() if date_to else 'Present'}"
    )
    tier_label = risk_category.upper() if risk_category else "ALL TIERS"

    banner = Table(
        [
            [Paragraph("ASTERION – Executive Risk Summary", title_style)],
            [
                Paragraph(
                    f"Generated: {generated_at} | Requested by: {user.email} ({user.role})",
                    subtitle_style,
                )
            ],
            [
                Paragraph(
                    f"Reporting Period: {period_label} | Risk Filter: {tier_label}",
                    subtitle_style,
                )
            ],
        ],
        colWidths=[7.2 * inch],
    )
    banner.setStyle(
        TableStyle(
            [
                ("BACKGROUND", (0, 0), (-1, -1), NAVY),
                ("LEFTPADDING", (0, 0), (-1, -1), 14),
                ("RIGHTPADDING", (0, 0), (-1, -1), 14),
                ("TOPPADDING", (0, 0), (0, 0), 12),
                ("BOTTOMPADDING", (0, -1), (-1, -1), 12),
            ]
        )
    )

    story: list[Any] = [banner, Spacer(1, 14)]

    # Section 1: Executive Portfolio Summary
    story.append(Paragraph("1. Executive Portfolio Summary", h2_style))
    avg_prob = overview["avg_predicted_default_probability"]
    ver_rate = overview["verified_default_rate"]
    summary_rows = [
        ["Metric", "Value", "Notes"],
        [
            "Total Dataset Applications",
            f"{overview.get('total_dataset_applications', 0):,}",
            "Uploaded dataset rows accessible to user",
        ],
        [
            "Total Scored Predictions",
            f"{overview['total_applications']:,}",
            "Predictions matching active reporting filters",
        ],
        [
            "Average Estimated Default Prob.",
            f"{avg_prob * 100:.2f}%" if avg_prob is not None else "N/A",
            "Mean model-estimated default probability",
        ],
        [
            "Verified Actual Default Rate",
            f"{ver_rate * 100:.2f}%" if ver_rate is not None else "N/A",
            f"Computed strictly from {overview['verified_outcome_count']:,} verified outcomes",
        ],
    ]
    summary_table = Table(summary_rows, colWidths=[2.3 * inch, 1.4 * inch, 3.5 * inch])
    summary_table.setStyle(
        TableStyle(
            [
                ("BACKGROUND", (0, 0), (-1, 0), SLATE),
                ("TEXTCOLOR", (0, 0), (-1, 0), colors.white),
                ("FONTNAME", (0, 0), (-1, 0), "Helvetica-Bold"),
                ("FONTSIZE", (0, 0), (-1, -1), 9),
                ("ROWBACKGROUNDS", (0, 1), (-1, -1), [colors.white, LIGHT_BG]),
                ("GRID", (0, 0), (-1, -1), 0.5, colors.HexColor("#CBD5E1")),
                ("PADDING", (0, 0), (-1, -1), 6),
            ]
        )
    )
    story.extend([summary_table, Spacer(1, 12)])

    # Section 2: Risk Distribution Table + Chart
    story.append(Paragraph("2. Risk Tier Distribution", h2_style))
    dist_rows = [["Risk Category", "Count", "Share (%)"]]
    for b in overview["risk_distribution"]:
        dist_rows.append(
            [b["category"].upper(), f"{b['count']:,}", f"{b['percentage']:.2f}%"]
        )
    dist_table = Table(dist_rows, colWidths=[2.4 * inch, 2.4 * inch, 2.4 * inch])
    dist_table.setStyle(
        TableStyle(
            [
                ("BACKGROUND", (0, 0), (-1, 0), TEAL),
                ("TEXTCOLOR", (0, 0), (-1, 0), colors.white),
                ("FONTNAME", (0, 0), (-1, 0), "Helvetica-Bold"),
                ("FONTSIZE", (0, 0), (-1, -1), 9),
                ("GRID", (0, 0), (-1, -1), 0.5, colors.HexColor("#CBD5E1")),
                ("PADDING", (0, 0), (-1, -1), 6),
            ]
        )
    )
    story.extend([dist_table, Spacer(1, 10)])

    counts = [b["count"] for b in overview["risk_distribution"]]
    if any(counts):
        drawing = Drawing(400, 150)
        chart = VerticalBarChart()
        chart.x = 45
        chart.y = 25
        chart.height = 105
        chart.width = 320
        chart.data = [counts]
        chart.categoryAxis.categoryNames = [
            b["category"].upper() for b in overview["risk_distribution"]
        ]
        chart.valueAxis.valueMin = 0
        chart.bars[0].fillColor = TEAL
        drawing.add(chart)
        story.extend([drawing, Spacer(1, 10)])

    # Section 3: Active ML Model Evaluation
    story.append(Paragraph("3. Active ML Model & Evaluation Metrics", h2_style))
    am = overview.get("active_model")
    if am:
        eval_date = (
            am["evaluated_at"].strftime("%Y-%m-%d")
            if isinstance(am.get("evaluated_at"), datetime)
            else str(am.get("evaluated_at") or "N/A")
        )
        model_rows = [
            ["Model Name", "Version", "Split", "Dataset", "Evaluated On"],
            [
                str(am["model_name"]),
                str(am["version"]),
                str(am.get("evaluation_split") or "test"),
                str(am.get("evaluation_dataset") or "credit_risk_v1"),
                eval_date,
            ],
            ["ROC-AUC", "PR-AUC", "F1 Score", "Brier Score", "ECE"],
            [
                str(am.get("roc_auc") or "N/A"),
                str(am.get("pr_auc") or "N/A"),
                str(am.get("f1_score") or "N/A"),
                str(am.get("brier_score") or "N/A"),
                str(am.get("ece") if am.get("ece") is not None else "N/A"),
            ],
        ]
        model_table = Table(model_rows, colWidths=[1.44 * inch] * 5)
        model_table.setStyle(
            TableStyle(
                [
                    ("BACKGROUND", (0, 0), (-1, 0), SLATE),
                    ("TEXTCOLOR", (0, 0), (-1, 0), colors.white),
                    ("BACKGROUND", (0, 2), (-1, 2), SLATE),
                    ("TEXTCOLOR", (0, 2), (-1, 2), colors.white),
                    ("FONTNAME", (0, 0), (-1, 0), "Helvetica-Bold"),
                    ("FONTNAME", (0, 2), (-1, 2), "Helvetica-Bold"),
                    ("FONTSIZE", (0, 0), (-1, -1), 8.5),
                    ("GRID", (0, 0), (-1, -1), 0.5, colors.HexColor("#CBD5E1")),
                    ("PADDING", (0, 0), (-1, -1), 6),
                ]
            )
        )
        story.extend([model_table, Spacer(1, 12)])
    else:
        story.append(Paragraph("No active model is currently registered.", body_style))

    # Section 4: Observations, Limitations & Disclaimer
    story.append(Paragraph("4. Observations, Limitations & Disclaimer", h2_style))
    observations = [
        "• Predicted default probabilities are calibrated statistical risk estimates and must not be treated as guaranteed financial outcomes.",
        "• Actual default rates are computed strictly from records with verified outcome labels; unverified applications are never counted as non-defaults.",
        "• Model evaluation metrics reflect held-out benchmark performance on the specified evaluation split and should be monitored for drift over time.",
        "• Automated risk scores are intended as decision-support signals for qualified analysts, not standalone credit underwriting decisions.",
    ]
    for obs in observations:
        story.append(Paragraph(obs, body_style))
        story.append(Spacer(1, 4))

    doc.build(story, onFirstPage=_draw_page_chrome, onLaterPages=_draw_page_chrome)
    return buf.getvalue()
