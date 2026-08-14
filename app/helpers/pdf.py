import io
from datetime import datetime
from reportlab.lib.pagesizes import letter
from reportlab.lib import colors
from reportlab.platypus import SimpleDocTemplate, Paragraph, Spacer, Table, TableStyle, HRFlowable
from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
from app.helpers.currency import format_inr

def generate_receipt_pdf(payment, booking, customer, provider=None) -> bytes:
    """Generate a clean, professional PDF payment receipt using ReportLab."""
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
    
    # Custom styles
    title_style = ParagraphStyle(
        'ReceiptTitle',
        parent=styles['Heading1'],
        fontSize=22,
        leading=26,
        textColor=colors.HexColor('#2C67F2'),
        fontName='Helvetica-Bold'
    )
    subtitle_style = ParagraphStyle(
        'ReceiptSubtitle',
        parent=styles['Normal'],
        fontSize=10,
        leading=14,
        textColor=colors.HexColor('#6B7280')
    )
    section_heading = ParagraphStyle(
        'SectionHeading',
        parent=styles['Heading3'],
        fontSize=12,
        leading=16,
        textColor=colors.HexColor('#111827'),
        fontName='Helvetica-Bold'
    )
    cell_style = ParagraphStyle(
        'TableCell',
        parent=styles['Normal'],
        fontSize=9,
        leading=12,
        textColor=colors.HexColor('#374151')
    )
    cell_bold = ParagraphStyle(
        'TableCellBold',
        parent=styles['Normal'],
        fontSize=9,
        leading=12,
        textColor=colors.HexColor('#111827'),
        fontName='Helvetica-Bold'
    )

    elements = []

    # Header Row (Company Logo / Name & Receipt Label)
    header_data = [
        [
            Paragraph("<b>AnySolution</b><br/><font size=9 color='#6B7280'>On-Demand Home Services & Repairs</font>", title_style),
            Paragraph(f"<b>OFFICIAL RECEIPT</b><br/><font size=9 color='#6B7280'>Receipt #: REC-{payment.id:06d}<br/>Date: {payment.payment_date.strftime('%d %b %Y') if payment.payment_date else datetime.now().strftime('%d %b %Y')}</font>", subtitle_style)
        ]
    ]
    header_table = Table(header_data, colWidths=[320, 210])
    header_table.setStyle(TableStyle([
        ('VALIGN', (0, 0), (-1, -1), 'TOP'),
        ('ALIGN', (1, 0), (1, 0), 'RIGHT'),
    ]))
    elements.append(header_table)
    elements.append(Spacer(1, 15))
    elements.append(HRFlowable(width="100%", thickness=1, color=colors.HexColor('#E5E7EB'), spaceBefore=5, spaceAfter=15))

    # Billing & Service Details
    cust_info = f"<b>Billed To:</b><br/>{customer.name}<br/>{customer.email or 'N/A'}<br/>{customer.phone or 'N/A'}"
    prov_name = provider.name if provider else "Assigned Specialist"
    prov_comp = provider.company_name if provider and provider.company_name else "AnySolution Verified Partner"
    prov_info = f"<b>Service Provider:</b><br/>{prov_name}<br/>{prov_comp}<br/>Txn ID: {payment.transaction_id}"
    
    info_data = [
        [Paragraph(cust_info, cell_style), Paragraph(prov_info, cell_style)]
    ]
    info_table = Table(info_data, colWidths=[270, 260])
    info_table.setStyle(TableStyle([
        ('VALIGN', (0, 0), (-1, -1), 'TOP'),
        ('BACKGROUND', (0, 0), (-1, -1), colors.HexColor('#F9FAFB')),
        ('PADDING', (0, 0), (-1, -1), 10),
        ('BOX', (0, 0), (-1, -1), 0.5, colors.HexColor('#E5E7EB')),
    ]))
    elements.append(info_table)
    elements.append(Spacer(1, 20))

    # Booking & Payment Line Items
    elements.append(Paragraph("Service & Payment Breakdown", section_heading))
    elements.append(Spacer(1, 8))

    svc_desc = "On-Demand Service Booking"
    if booking:
        if booking.service_request:
            svc_desc = booking.service_request.title
        elif booking.service_type:
            svc_desc = f"{booking.service_type.capitalize()} Service"

    b_date = booking.booking_date.strftime('%d %b %Y') if booking and booking.booking_date else 'N/A'
    b_time = f"{booking.start_time or ''} - {booking.end_time or ''}" if booking else 'N/A'

    table_data = [
        [
            Paragraph("<b>Description</b>", cell_bold),
            Paragraph("<b>Schedule</b>", cell_bold),
            Paragraph("<b>Payment Method</b>", cell_bold),
            Paragraph("<b>Status</b>", cell_bold),
            Paragraph("<b>Amount</b>", cell_bold)
        ],
        [
            Paragraph(f"{svc_desc}<br/><font color='#6B7280' size=8>Booking ID: #{booking.id if booking else 'N/A'}</font>", cell_style),
            Paragraph(f"{b_date}<br/><font color='#6B7280' size=8>{b_time}</font>", cell_style),
            Paragraph(payment.payment_method.upper(), cell_style),
            Paragraph(payment.status.capitalize(), cell_style),
            Paragraph(f"<b>{format_inr(payment.amount)}</b>", cell_bold)
        ],
    ]

    # Add Refund row if applicable
    if payment.refund_status in ["processing", "completed"] and payment.refund_amount > 0:
        table_data.append([
            Paragraph("<b>Refund Issued</b><br/><font color='#6B7280' size=8>" + (payment.refund_reason or "Customer refund") + "</font>", cell_style),
            Paragraph(payment.refunded_at.strftime('%d %b %Y') if payment.refunded_at else 'Recent', cell_style),
            Paragraph("-", cell_style),
            Paragraph(payment.refund_status.capitalize(), cell_style),
            Paragraph(f"<font color='red'>-{format_inr(payment.refund_amount)}</font>", cell_bold)
        ])

    items_table = Table(table_data, colWidths=[180, 110, 85, 75, 80])
    items_table.setStyle(TableStyle([
        ('BACKGROUND', (0, 0), (-1, 0), colors.HexColor('#F3F4F6')),
        ('PADDING', (0, 0), (-1, -1), 8),
        ('GRID', (0, 0), (-1, -1), 0.5, colors.HexColor('#E5E7EB')),
        ('VALIGN', (0, 0), (-1, -1), 'MIDDLE'),
        ('ALIGN', (4, 0), (4, -1), 'RIGHT'),
    ]))
    elements.append(items_table)
    elements.append(Spacer(1, 15))

    # Summary Row
    net_paid = payment.amount - (payment.refund_amount if payment.refund_status in ["processing", "completed"] else 0.0)
    summary_data = [
        ["", Paragraph("<b>Total Amount:</b>", cell_bold), Paragraph(format_inr(payment.amount), cell_bold)],
        ["", Paragraph("<b>Net Settled:</b>", cell_bold), Paragraph(format_inr(net_paid), cell_bold)],
    ]
    summary_table = Table(summary_data, colWidths=[315, 135, 80])
    summary_table.setStyle(TableStyle([
        ('ALIGN', (1, 0), (-1, -1), 'RIGHT'),
        ('PADDING', (0, 0), (-1, -1), 4),
    ]))
    elements.append(summary_table)
    elements.append(Spacer(1, 30))

    # Footer note
    footer_text = (
        "<b>Thank you for choosing AnySolution!</b><br/>"
        "For any inquiries or assistance regarding this receipt, please reach out to support@anysolution.com "
        "or call +91 98765 43210. This is a computer-generated tax invoice and receipt."
    )
    elements.append(Paragraph(footer_text, subtitle_style))

    doc.build(elements)
    buffer.seek(0)
    return buffer.getvalue()
