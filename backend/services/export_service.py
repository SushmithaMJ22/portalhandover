import csv
import io
from openpyxl import Workbook
from reportlab.lib.pagesizes import letter
from reportlab.pdfgen import canvas
from typing import List
from models import HandoverRecord

class ExportService:
    def to_csv(self, records: List[HandoverRecord]) -> io.StringIO:
        output = io.StringIO()
        writer = csv.writer(output)
        
        # Header
        writer.writerow([
            "Customer Name", "Contact", "Region", "PS Engineer", "Sales Person",
            "Product", "Sub-product", "Platform", "Solution", "Support Ticket",
            "Support Reviewer", "Remarks", "Created Date"
        ])
        
        for r in records:
            writer.writerow([
                r.customer.name, r.customer.contact_person, r.customer.region,
                r.ps_engineer, r.sales_person, r.product, r.sub_product or "N/A",
                r.platform, r.solution or "N/A", r.support_ticket, r.support_reviewer,
                r.remarks, r.created_at.strftime("%Y-%m-%d %H:%M")
            ])
            
        output.seek(0)
        return output

    def to_xlsx(self, records: List[HandoverRecord]) -> io.BytesIO:
        wb = Workbook()
        ws = wb.active
        ws.title = "Handover Reports"
        
        headers = [
            "Customer Name", "Contact", "Region", "PS Engineer", "Sales Person",
            "Product", "Sub-product", "Platform", "Solution", "Support Ticket",
            "Support Reviewer", "Remarks", "Created Date"
        ]
        ws.append(headers)
        
        for r in records:
            ws.append([
                r.customer.name, r.customer.contact_person, r.customer.region,
                r.ps_engineer, r.sales_person, r.product, r.sub_product or "N/A",
                r.platform, r.solution or "N/A", r.support_ticket, r.support_reviewer,
                r.remarks, r.created_at.strftime("%Y-%m-%d %H:%M")
            ])
            
        output = io.BytesIO()
        wb.save(output)
        output.seek(0)
        return output

    def to_pdf(self, records: List[HandoverRecord]) -> io.BytesIO:
        output = io.BytesIO()
        p = canvas.Canvas(output, pagesize=letter)
        width, height = letter
        
        y = height - 50
        p.setFont("Helvetica-Bold", 16)
        p.drawString(50, y, "Handover Records Report")
        y -= 30
        
        p.setFont("Helvetica", 10)
        for r in records:
            if y < 100:
                p.showPage()
                y = height - 50
                
            p.drawString(50, y, f"Customer: {r.customer.name} | Product: {r.product} | Engineer: {r.ps_engineer}")
            y -= 15
            p.drawString(50, y, f"Platform: {r.platform} | Sub-Product: {r.sub_product or 'N/A'} | Solution: {r.solution or 'N/A'}")
            y -= 15
            p.drawString(50, y, f"Ticket: {r.support_ticket} | Date: {r.created_at.strftime('%Y-%m-%d')}")
            y -= 25
            
        p.save()
        output.seek(0)
        return output

export_service = ExportService()
