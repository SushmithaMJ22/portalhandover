from fastapi import APIRouter, Depends, HTTPException, Query 
from fastapi.responses import StreamingResponse 
from sqlalchemy.orm import Session 
from database import get_db 
from models import HandoverRecord 
from core.dependencies import require_any_role 
from datetime import datetime, timedelta 
import csv 
import io 

router = APIRouter(prefix="/reports", tags=["reports"]) 

def get_date_range(period: str): 
    now = datetime.utcnow() 
    if period == "7d": 
        return now - timedelta(days=7) 
    elif period == "30d": 
        return now - timedelta(days=30) 
    elif period == "qtd": 
        quarter_start_month = ((now.month - 1) // 3) * 3 + 1 
        return datetime(now.year, quarter_start_month, 1) 
    elif period == "ytd": 
        return datetime(now.year, 1, 1) 
    else: 
        return now - timedelta(days=30) 

def get_handovers_for_period(db: Session, period: str): 
    start_date = get_date_range(period) 
    return db.query(HandoverRecord).filter( 
        HandoverRecord.created_at >= start_date 
    ).order_by(HandoverRecord.created_at.desc()).all() 

@router.get("/export") 
def export_report( 
    period: str = Query(default="30d"), 
    format: str = Query(default="csv"), 
    db: Session = Depends(get_db), 
    current_user = Depends(require_any_role) 
): 
    try: 
        handovers = get_handovers_for_period(db, period) 

        if format == "csv": 
            return export_csv(handovers, period) 
        elif format == "xlsx": 
            return export_excel(handovers, period) 
        elif format == "pdf": 
            return export_pdf(handovers, period) 
        else: 
            raise HTTPException(status_code=400, detail="Invalid format") 

    except HTTPException: 
        raise 
    except Exception as e: 
        print(f"Export error: {str(e)}") 
        raise HTTPException(status_code=500, detail=f"Export failed: {str(e)}") 


def export_csv(handovers, period): 
    output = io.StringIO() 
    writer = csv.writer(output) 

    # Header 
    writer.writerow([ 
        'ID', 'Customer Name', 'Contact Person', 'Phone', 
        'Email', 'Region', 'Product', 'Sub Product', 
        'Platform', 'Solution', 'PS Engineer', 'Sales Person', 
        'PS Reviewer', 'Support Ticket', 'Support Reviewer', 
        'Remarks', 'Status', 'Created At' 
    ]) 

    # Rows 
    for h in handovers: 
        writer.writerow([ 
            h.id, 
            h.customer_name or '', 
            h.contact_person or '', 
            h.contact_phone or '', 
            h.contact_email or '', 
            h.region or '', 
            h.product or '', 
            h.sub_product or 'N/A', 
            h.platform or '', 
            h.solution or 'N/A', 
            h.ps_engineer or '', 
            h.sales_person or '', 
            h.ps_reviewer or '', 
            h.support_ticket or '', 
            h.support_reviewer or '', 
            h.remarks or '', 
            h.status or 'active', 
            h.created_at.strftime('%Y-%m-%d %H:%M') if h.created_at else '' 
        ]) 

    output.seek(0) 
    filename = f"handover_report_{period}_{datetime.now().strftime('%Y%m%d')}.csv" 

    return StreamingResponse( 
        io.BytesIO(output.getvalue().encode('utf-8-sig')), 
        media_type="text/csv", 
        headers={"Content-Disposition": f"attachment; filename={filename}"} 
    ) 


def export_excel(handovers, period): 
    try: 
        from openpyxl import Workbook 
        from openpyxl.styles import Font, PatternFill, Alignment 
    except ImportError: 
        raise HTTPException(status_code=500, detail="openpyxl not installed") 

    wb = Workbook() 
    ws = wb.active 
    ws.title = "Handover Report" 

    # Header style 
    header_font = Font(bold=True, color="FFFFFF") 
    header_fill = PatternFill(start_color="4F46E5", end_color="4F46E5", fill_type="solid") 

    headers = [ 
        'ID', 'Customer Name', 'Contact Person', 'Phone', 
        'Email', 'Region', 'Product', 'Sub Product', 
        'Platform', 'Solution', 'PS Engineer', 'Sales Person', 
        'PS Reviewer', 'Support Ticket', 'Support Reviewer', 
        'Remarks', 'Status', 'Created At' 
    ] 

    for col, header in enumerate(headers, 1): 
        cell = ws.cell(row=1, column=col, value=header) 
        cell.font = header_font 
        cell.fill = header_fill 
        cell.alignment = Alignment(horizontal='center') 
        ws.column_dimensions[cell.column_letter].width = 18 

    # Data rows 
    for row, h in enumerate(handovers, 2): 
        ws.cell(row=row, column=1, value=h.id) 
        ws.cell(row=row, column=2, value=h.customer_name or '') 
        ws.cell(row=row, column=3, value=h.contact_person or '') 
        ws.cell(row=row, column=4, value=h.contact_phone or '') 
        ws.cell(row=row, column=5, value=h.contact_email or '') 
        ws.cell(row=row, column=6, value=h.region or '') 
        ws.cell(row=row, column=7, value=h.product or '') 
        ws.cell(row=row, column=8, value=h.sub_product or 'N/A') 
        ws.cell(row=row, column=9, value=h.platform or '') 
        ws.cell(row=row, column=10, value=h.solution or 'N/A') 
        ws.cell(row=row, column=11, value=h.ps_engineer or '') 
        ws.cell(row=row, column=12, value=h.sales_person or '') 
        ws.cell(row=row, column=13, value=h.ps_reviewer or '') 
        ws.cell(row=row, column=14, value=h.support_ticket or '') 
        ws.cell(row=row, column=15, value=h.support_reviewer or '') 
        ws.cell(row=row, column=16, value=h.remarks or '') 
        ws.cell(row=row, column=17, value=h.status or 'active') 
        ws.cell(row=row, column=18, value=h.created_at.strftime('%Y-%m-%d') if h.created_at else '') 

    output = io.BytesIO() 
    wb.save(output) 
    output.seek(0) 
    filename = f"handover_report_{period}_{datetime.now().strftime('%Y%m%d')}.xlsx" 

    return StreamingResponse( 
        output, 
        media_type="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet", 
        headers={"Content-Disposition": f"attachment; filename={filename}"} 
    ) 


def export_pdf(handovers, period): 
    try: 
        from reportlab.lib.pagesizes import landscape, A4 
        from reportlab.lib import colors 
        from reportlab.platypus import SimpleDocTemplate, Table, TableStyle, Paragraph, Spacer 
        from reportlab.lib.styles import getSampleStyleSheet 
    except ImportError: 
        raise HTTPException(status_code=500, detail="reportlab not installed") 

    output = io.BytesIO() 
    doc = SimpleDocTemplate(output, pagesize=landscape(A4)) 
    styles = getSampleStyleSheet() 
    elements = [] 

    # Title 
    elements.append(Paragraph(f"Handover Report — {period.upper()}", styles['Title'])) 
    elements.append(Paragraph(f"Generated: {datetime.now().strftime('%Y-%m-%d %H:%M')}", styles['Normal'])) 
    elements.append(Spacer(1, 20)) 

    # Table data 
    data = [['Customer', 'Region', 'Product', 'Platform', 'Engineer', 'Ticket', 'Status', 'Date']] 
    for h in handovers: 
        data.append([ 
            h.customer_name or '', 
            h.region or '', 
            h.product or '', 
            h.platform or '', 
            h.ps_engineer or '', 
            h.support_ticket or '', 
            h.status or 'active', 
            h.created_at.strftime('%Y-%m-%d') if h.created_at else '' 
        ]) 

    table = Table(data, repeatRows=1) 
    table.setStyle(TableStyle([ 
        ('BACKGROUND', (0, 0), (-1, 0), colors.HexColor('#4F46E5')), 
        ('TEXTCOLOR', (0, 0), (-1, 0), colors.white), 
        ('FONTNAME', (0, 0), (-1, 0), 'Helvetica-Bold'), 
        ('FONTSIZE', (0, 0), (-1, 0), 10), 
        ('ALIGN', (0, 0), (-1, -1), 'LEFT'), 
        ('FONTSIZE', (0, 1), (-1, -1), 9), 
        ('ROWBACKGROUNDS', (0, 1), (-1, -1), [colors.white, colors.HexColor('#F3F4F6')]), 
        ('GRID', (0, 0), (-1, -1), 0.5, colors.HexColor('#E5E7EB')), 
        ('PADDING', (0, 0), (-1, -1), 6), 
    ])) 
    elements.append(table) 
    doc.build(elements) 
    output.seek(0) 
    filename = f"handover_report_{period}_{datetime.now().strftime('%Y%m%d')}.pdf" 

    return StreamingResponse( 
        output, 
        media_type="application/pdf", 
        headers={"Content-Disposition": f"attachment; filename={filename}"} 
    ) 


@router.get("/summary") 
def get_summary( 
    period: str = Query(default="30d"), 
    db: Session = Depends(get_db), 
    current_user = Depends(require_any_role) 
): 
    try: 
        handovers = get_handovers_for_period(db, period) 
        return { 
            "total": len(handovers), 
            "period": period 
        } 
    except Exception as e: 
        raise HTTPException(status_code=500, detail=str(e)) 
