"""
ReportLab PDF Generation Service for AI Interview Reports.
"""
import io
from typing import Dict, Any, List
from reportlab.lib.pagesizes import letter
from reportlab.lib import colors
from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
from reportlab.platypus import SimpleDocTemplate, Paragraph, Spacer, Table, TableStyle, HRFlowable

def generate_interview_pdf(report_data: Dict[str, Any]) -> io.BytesIO:
    """
    Generates a professional PDF interview assessment report.
    Returns an in-memory BytesIO buffer.
    """
    buffer = io.BytesIO()
    doc = SimpleDocTemplate(
        buffer,
        pagesize=letter,
        rightMargin=40,
        leftMargin=40,
        topMargin=40,
        bottomMargin=40
    )

    styles = getSampleStyleSheet()
    title_style = ParagraphStyle(
        'DocTitle',
        parent=styles['Heading1'],
        fontSize=20,
        leading=24,
        textColor=colors.HexColor("#1e293b"),
        spaceAfter=10
    )
    subtitle_style = ParagraphStyle(
        'DocSubtitle',
        parent=styles['Normal'],
        fontSize=11,
        leading=14,
        textColor=colors.HexColor("#64748b"),
        spaceAfter=15
    )
    section_style = ParagraphStyle(
        'SectionHeading',
        parent=styles['Heading2'],
        fontSize=13,
        leading=17,
        textColor=colors.HexColor("#0f172a"),
        spaceBefore=12,
        spaceAfter=6
    )
    body_style = ParagraphStyle(
        'BodyDark',
        parent=styles['Normal'],
        fontSize=9.5,
        leading=13,
        textColor=colors.HexColor("#334155")
    )
    bold_body_style = ParagraphStyle(
        'BoldBody',
        parent=body_style,
        fontName="Helvetica-Bold"
    )

    story = []

    # Title & Subtitle
    story.append(Paragraph("AI Interview Coach — Performance Assessment", title_style))
    meta_text = f"Role: <b>{report_data.get('role', 'N/A')}</b> &nbsp;|&nbsp; Company: <b>{report_data.get('company', 'N/A')}</b> &nbsp;|&nbsp; Type: <b>{report_data.get('interview_type', 'Technical')}</b> &nbsp;|&nbsp; Difficulty: <b>{report_data.get('difficulty', 'Medium')}</b>"
    story.append(Paragraph(meta_text, subtitle_style))
    story.append(HRFlowable(width="100%", thickness=1, color=colors.HexColor("#cbd5e1"), spaceAfter=15))

    # Score Metrics Table
    overall = report_data.get('overall_score', 0.0)
    star_score = report_data.get('star_score', 0.0)
    tech = report_data.get('technical_score', 0.0)
    comm = report_data.get('communication_score', 0.0)
    conf = report_data.get('confidence_score', 0.0)

    score_data = [
        ["Overall Score", "STAR Score", "Technical", "Communication", "Confidence"],
        [f"{overall:.0f}%", f"{star_score:.0f}%", f"{tech:.0f}%", f"{comm:.0f}%", f"{conf:.0f}%"]
    ]
    score_table = Table(score_data, colWidths=[105, 105, 105, 105, 105])
    score_table.setStyle(TableStyle([
        ('BACKGROUND', (0, 0), (-1, 0), colors.HexColor("#f1f5f9")),
        ('TEXTCOLOR', (0, 0), (-1, 0), colors.HexColor("#475569")),
        ('FONTNAME', (0, 0), (-1, 0), 'Helvetica-Bold'),
        ('FONTSIZE', (0, 0), (-1, 0), 9),
        ('ALIGN', (0, 0), (-1, -1), 'CENTER'),
        ('VALIGN', (0, 0), (-1, -1), 'MIDDLE'),
        ('BACKGROUND', (0, 1), (-1, 1), colors.HexColor("#f8fafc")),
        ('FONTNAME', (0, 1), (-1, 1), 'Helvetica-Bold'),
        ('FONTSIZE', (0, 1), (-1, 1), 14),
        ('TEXTCOLOR', (0, 1), (-1, 1), colors.HexColor("#2563eb")),
        ('GRID', (0, 0), (-1, -1), 0.5, colors.HexColor("#cbd5e1")),
        ('BOTTOMPADDING', (0, 0), (-1, -1), 6),
        ('TOPPADDING', (0, 0), (-1, -1), 6),
    ]))
    story.append(score_table)
    story.append(Spacer(1, 15))

    # Executive Summary
    story.append(Paragraph("Evaluation Summary", section_style))
    summary_text = report_data.get('summary', 'No summary provided.')
    story.append(Paragraph(summary_text, body_style))
    story.append(Spacer(1, 10))

    # Speaking & Visual Delivery Indicators (Phase 4)
    speaking = report_data.get('speaking_metrics') or {}
    visual = report_data.get('visual_metrics') or {}
    if speaking.get('analyzed_responses') or visual.get('analyzed_videos'):
        story.append(Paragraph("Speaking & Visual Communication Indicators", section_style))
        sp_wpm = speaking.get('avg_words_per_minute', 0.0)
        sp_fillers = speaking.get('total_filler_words', 0)
        sp_pauses = speaking.get('total_long_pauses', 0)
        vis_face = visual.get('avg_face_visibility_pct', 0.0)
        vis_gaze = visual.get('avg_camera_gaze_pct', 0.0)
        vis_post = visual.get('avg_posture_stability_score', 0.0)

        av_data = [
            ["Speaking Pace", "Filler Words", "Long Pauses", "Face Visibility", "Camera Gaze", "Posture Stability"],
            [f"{sp_wpm} WPM", str(sp_fillers), str(sp_pauses), f"{vis_face}%", f"{vis_gaze}%", f"{vis_post}%"]
        ]
        av_table = Table(av_data, colWidths=[88, 88, 88, 88, 88, 90])
        av_table.setStyle(TableStyle([
            ('BACKGROUND', (0, 0), (-1, 0), colors.HexColor("#eef2ff")),
            ('TEXTCOLOR', (0, 0), (-1, 0), colors.HexColor("#3730a3")),
            ('FONTNAME', (0, 0), (-1, 0), 'Helvetica-Bold'),
            ('FONTSIZE', (0, 0), (-1, 0), 8),
            ('ALIGN', (0, 0), (-1, -1), 'CENTER'),
            ('GRID', (0, 0), (-1, -1), 0.5, colors.HexColor("#cbd5e1")),
            ('FONTSIZE', (0, 1), (-1, 1), 10),
            ('FONTNAME', (0, 1), (-1, 1), 'Helvetica-Bold'),
            ('BOTTOMPADDING', (0, 0), (-1, -1), 5),
            ('TOPPADDING', (0, 0), (-1, -1), 5),
        ]))
        story.append(av_table)
        disclaimer = visual.get("disclaimer")
        if disclaimer:
            story.append(Spacer(1, 4))
            story.append(Paragraph(f"<i>Note: {disclaimer}</i>", ParagraphStyle('Disclaimer', parent=body_style, fontSize=7.5, textColor=colors.HexColor("#64748b"))))
        story.append(Spacer(1, 10))

    # Strengths & Weaknesses Table
    strengths = report_data.get('strengths', [])
    weaknesses = report_data.get('weaknesses', [])
    recommendations = report_data.get('recommendations', [])

    str_bullets = "<br/>".join([f"• {s}" for s in strengths]) if strengths else "None noted."
    weak_bullets = "<br/>".join([f"• {w}" for w in weaknesses]) if weaknesses else "None noted."

    sw_data = [
        ["Key Strengths", "Areas for Improvement"],
        [Paragraph(str_bullets, body_style), Paragraph(weak_bullets, body_style)]
    ]
    sw_table = Table(sw_data, colWidths=[265, 265])
    sw_table.setStyle(TableStyle([
        ('BACKGROUND', (0, 0), (0, 0), colors.HexColor("#ecfdf5")),
        ('BACKGROUND', (1, 0), (1, 0), colors.HexColor("#fff1f2")),
        ('TEXTCOLOR', (0, 0), (0, 0), colors.HexColor("#065f46")),
        ('TEXTCOLOR', (1, 0), (1, 0), colors.HexColor("#9f1239")),
        ('FONTNAME', (0, 0), (-1, 0), 'Helvetica-Bold'),
        ('GRID', (0, 0), (-1, -1), 0.5, colors.HexColor("#cbd5e1")),
        ('TOPPADDING', (0, 0), (-1, -1), 6),
        ('BOTTOMPADDING', (0, 0), (-1, -1), 6),
        ('LEFTPADDING', (0, 0), (-1, -1), 8),
        ('RIGHTPADDING', (0, 0), (-1, -1), 8),
    ]))
    story.append(sw_table)
    story.append(Spacer(1, 10))

    # Actionable Recommendations
    if recommendations:
        story.append(Paragraph("Recommended Action Items", section_style))
        rec_text = "<br/>".join([f"• <b>{r}</b>" for r in recommendations])
        story.append(Paragraph(rec_text, body_style))
        story.append(Spacer(1, 12))

    # Detailed Q&A Transcript
    story.append(Paragraph("Question Transcript & Feedback", section_style))
    questions = report_data.get('questions', [])
    for q in questions:
        q_num = getattr(q, 'question_number', None) if not isinstance(q, dict) else q.get('question_number', 1)
        q_text = getattr(q, 'question_text', '') if not isinstance(q, dict) else q.get('question_text', '')
        u_ans = getattr(q, 'user_answer', 'No response provided.') if not isinstance(q, dict) else q.get('user_answer', 'No response provided.')
        score = getattr(q, 'score', 0.0) if not isinstance(q, dict) else q.get('score', 0.0)
        feedback = getattr(q, 'feedback_text', 'No feedback recorded.') if not isinstance(q, dict) else q.get('feedback_text', 'No feedback recorded.')
        
        q_num = q_num or 1
        score = score or 0.0

        story.append(Paragraph(f"<b>Question #{q_num}</b> (Score: {score:.1f}/10)", bold_body_style))
        story.append(Paragraph(f"<i>{q_text}</i>", body_style))
        story.append(Spacer(1, 4))
        story.append(Paragraph(f"<b>Candidate Answer:</b> {u_ans}", body_style))
        story.append(Spacer(1, 4))
        story.append(Paragraph(f"<b>AI Feedback:</b> {feedback}", body_style))
        story.append(Spacer(1, 8))

    doc.build(story)
    buffer.seek(0)
    return buffer
