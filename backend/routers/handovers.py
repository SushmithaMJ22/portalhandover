import shutil, os
from pydantic import BaseModel, Field
from fastapi import APIRouter, Depends, HTTPException, status, Query, UploadFile, File
from sqlalchemy.orm import Session
from sqlalchemy import or_, and_
from typing import List , Optional
from datetime import datetime, timedelta
from database import get_db
from models import HandoverRecord, Customer, User, Document, DocType, ProductTaxonomy
from schemas import HandoverCreate, HandoverOut, HandoverUpdate
from core.taxonomy import TAXONOMY

def validate_taxonomy(db: Session, product: str, sub_product: str, platform: str, solution: str):
    if product not in TAXONOMY:
        raise HTTPException(status_code=400, detail=f"Invalid product: {product}")
    
    platforms = TAXONOMY[product].get("platforms", {})
    if platform not in platforms:
        raise HTTPException(status_code=400, detail=f"Invalid platform '{platform}' for product '{product}'")
    
    details = platforms[platform]
    valid_sub_products = details.get("sub_products", [])
    valid_solutions = details.get("solutions", [])

    if sub_product and sub_product not in valid_sub_products:
        raise HTTPException(status_code=400, detail=f"Invalid sub-product '{sub_product}' for platform '{platform}'")
    
    if not valid_sub_products and sub_product:
        raise HTTPException(status_code=400, detail=f"Sub-product must be null for platform '{platform}'")

    if solution and solution not in valid_solutions:
        raise HTTPException(status_code=400, detail=f"Invalid solution '{solution}' for platform '{platform}'")

    if not valid_solutions and solution:
        raise HTTPException(status_code=400, detail=f"Solution must be null for platform '{platform}'")
from core.dependencies import require_admin_or_above, require_any_role, get_current_user
from services.storage_service import storage_service

router = APIRouter(prefix="/handovers", tags=["handovers"])

@router.get("/") 
def get_handovers( 
    search: str = None, 
    product: str = None, 
    region: str = None, 
    skip: int = 0, 
    limit: int = 100, 
    db: Session = Depends(get_db), 
    current_user = Depends(require_any_role) 
): 
    try: 
        query = db.query(HandoverRecord) 
 
        if search: 
            query = query.filter( 
                HandoverRecord.customer_name.ilike(f"%{search}%") | 
                HandoverRecord.support_ticket.ilike(f"%{search}%") | 
                HandoverRecord.ps_engineer.ilike(f"%{search}%") 
            ) 
 
        if product and product != 'all': 
            query = query.filter(HandoverRecord.product == product) 
 
        if region and region != 'all': 
            query = query.filter(HandoverRecord.region == region) 
 
        total = query.count() 
        handovers = query.order_by( 
            HandoverRecord.created_at.desc() 
        ).offset(skip).limit(limit).all() 
 
        result = [] 
        for h in handovers: 
            result.append({ 
                "id": h.id, 
                "customer_name": h.customer_name or "N/A", 
                "contact_person": h.contact_person or "", 
                "region": h.region or "N/A", 
                "product": h.product or "N/A", 
                "sub_product": h.sub_product or "", 
                "platform": h.platform or "", 
                "solution": h.solution or "", 
                "ps_engineer": h.ps_engineer or "", 
                "sales_person": h.sales_person or "", 
                "ps_reviewer": h.ps_reviewer or "", 
                "support_ticket": h.support_ticket or "", 
                "support_reviewer": h.support_reviewer or "", 
                "remarks": h.remarks or "", 
                "status": h.status or "active", 
                "created_at": h.created_at.isoformat() if h.created_at else None, 
                "updated_at": h.updated_at.isoformat() if h.updated_at else None 
            }) 
 
        return {"items": result, "total": total} 
 
    except Exception as e: 
        print(f"Error fetching handovers: {str(e)}") 
        raise HTTPException(status_code=500, detail=str(e))

@router.get("/stats/dashboard") 
def get_dashboard_stats( 
    db: Session = Depends(get_db), 
    current_user = Depends(require_any_role) 
): 
    now = datetime.utcnow() 
    
    # Start of current month 
    month_start = datetime(now.year, now.month, 1) 
    
    # Total handovers 
    total = db.query(HandoverRecord).count() 
    
    # Handovers this month 
    this_month = db.query(HandoverRecord).filter( 
        HandoverRecord.created_at >= month_start 
    ).count() 
    
    # My handovers (created by current user) 
    my_handovers = db.query(HandoverRecord).filter( 
        HandoverRecord.created_by == current_user.id 
    ).count() 
    
    # Open support tickets (handovers with support_ticket not null) 
    open_tickets = db.query(HandoverRecord).filter( 
        HandoverRecord.support_ticket != None, 
        HandoverRecord.support_ticket != '', 
        HandoverRecord.status == 'active' 
    ).count() 
 
    # Handovers by product 
    from sqlalchemy import func 
    by_product = db.query( 
        HandoverRecord.product, 
        func.count(HandoverRecord.id).label('count') 
    ).group_by(HandoverRecord.product).all() 
 
    # Handovers by region 
    by_region = db.query( 
        HandoverRecord.region, 
        func.count(HandoverRecord.id).label('count') 
    ).group_by(HandoverRecord.region).all()
 
    # Recent 5 handovers 
    recent = db.query(HandoverRecord).order_by( 
        HandoverRecord.created_at.desc() 
    ).limit(5).all() 
 
    return { 
        "total_handovers": total, 
        "this_month": this_month, 
        "my_handovers": my_handovers, 
        "open_tickets": open_tickets, 
        "by_product": [{"product": r.product or "Unknown", "count": r.count} for r in by_product], 
        "by_region": [{"region": r.region or "Unknown", "count": r.count} for r in by_region], 
        "recent_handovers": [ 
            { 
                "id": h.id, 
                "customer_name": h.customer_name, 
                "region": h.region, 
                "product": h.product, 
                "platform": h.platform, 
                "ps_engineer": h.ps_engineer, 
                "status": h.status, 
                "created_at": h.created_at.isoformat() if h.created_at else None 
            } 
            for h in recent 
        ] 
    }

class HandoverCreate(BaseModel): 
    customer_name: str = Field(..., min_length=1, description="Required") 
    region: str = Field(..., min_length=1, description="Required") 
    contact_person: Optional[str] = None 
    contact_phone: Optional[str] = None 
    contact_email: Optional[str] = None 
    ps_engineer: Optional[str] = None 
    sales_person: Optional[str] = None 
    ps_reviewer: Optional[str] = None 
    support_ticket: Optional[str] = None 
    support_reviewer: Optional[str] = None 
    product: Optional[str] = None 
    sub_product: Optional[str] = None 
    platform: Optional[str] = None 
    solution: Optional[str] = None 
    remarks: Optional[str] = None 
    status: Optional[str] = 'active' 

@router.post("/") 
def create_handover( 
    data: HandoverCreate, 
    db: Session = Depends(get_db), 
    current_user = Depends(require_admin_or_above) 
): 
    try: 
        handover = HandoverRecord( 
            customer_name=data.customer_name, 
            contact_person=data.contact_person, 
            contact_phone=data.contact_phone, 
            contact_email=data.contact_email, 
            region=data.region, 
            ps_engineer=data.ps_engineer, 
            sales_person=data.sales_person, 
            ps_reviewer=data.ps_reviewer, 
            support_ticket=data.support_ticket, 
            support_reviewer=data.support_reviewer, 
            product=data.product, 
            sub_product=data.sub_product, 
            platform=data.platform, 
            solution=data.solution, 
            remarks=data.remarks, 
            status=data.status, 
            created_by=current_user.id 
        ) 
        db.add(handover) 
        db.commit() 
        db.refresh(handover) 
        return handover 
 
    except HTTPException: 
        raise 
    except Exception as e: 
        db.rollback() 
        print(f"Error creating handover: {str(e)}") 
        raise HTTPException( 
            status_code=500, 
            detail=f"Failed to create handover: {str(e)}" 
        )

@router.get("/{handover_id}", response_model=HandoverOut)
def get_handover(handover_id: int, db: Session = Depends(get_db), current_user: User = Depends(require_any_role)):
    handover = db.query(HandoverRecord).filter(HandoverRecord.id == handover_id).first()
    if not handover:
        raise HTTPException(status_code=404, detail="Handover record not found")
    return handover

@router.put("/{handover_id}", response_model=HandoverOut)
def update_handover(
    handover_id: int,
    handover_in: HandoverUpdate,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_admin_or_above)
):
    db_handover = db.query(HandoverRecord).filter(HandoverRecord.id == handover_id).first()
    if not db_handover:
        raise HTTPException(status_code=404, detail="Handover record not found")
    
    update_data = handover_in.dict(exclude_unset=True)
    
    # Validate taxonomy if any part is updated
    if any(k in update_data for k in ["product", "sub_product", "platform", "solution"]):
        validate_taxonomy(
            db,
            update_data.get("product", db_handover.product),
            update_data.get("sub_product", db_handover.sub_product),
            update_data.get("platform", db_handover.platform),
            update_data.get("solution", db_handover.solution)
        )
    for field, value in update_data.items():
        setattr(db_handover, field, value)
        
    db.commit()
    db.refresh(db_handover)
    return db_handover

@router.delete("/{handover_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_handover(handover_id: int, db: Session = Depends(get_db), current_user: User = Depends(require_admin_or_above)):
    db_handover = db.query(HandoverRecord).filter(HandoverRecord.id == handover_id).first()
    if not db_handover:
        raise HTTPException(status_code=404, detail="Handover record not found")
        
    # Delete documents first (storage level)
    for doc in db_handover.documents:
        storage_service.delete_file(doc.file_path)
        
    db.delete(db_handover)
    db.commit()
    return None

@router.post("/{handover_id}/documents") 
def upload_document( 
    handover_id: int, 
    doc_type: str = Query(...),  # receives as query param 
    file: UploadFile = File(...), 
    db: Session = Depends(get_db), 
    current_user = Depends(require_admin_or_above) 
): 
    # Verify handover exists 
    handover = db.query(HandoverRecord).filter( 
        HandoverRecord.id == handover_id 
    ).first() 
    if not handover: 
        raise HTTPException(status_code=404, detail="Handover not found") 
 
    # Save file 
    upload_dir = f"uploads/{handover_id}" 
    os.makedirs(upload_dir, exist_ok=True) 
    file_path = f"{upload_dir}/{file.filename}" 
 
    with open(file_path, "wb") as buffer: 
        shutil.copyfileobj(file.file, buffer) 
 
    # Save document record 
    doc = Document( 
        handover_id=handover_id, 
        doc_type=doc_type, 
        filename=file.filename, 
        file_path=file_path 
    ) 
    db.add(doc) 
    db.commit() 
    db.refresh(doc) 
    return doc 

@router.get("/{handover_id}/documents/{doc_id}")
def download_document(handover_id: int, doc_id: int, db: Session = Depends(get_db), current_user: User = Depends(require_any_role)):
    doc = db.query(Document).filter(
        Document.id == doc_id,
        Document.handover_id == handover_id
    ).first()
    if not doc:
        raise HTTPException(status_code=404, detail="Document not found")
        
    return storage_service.get_file_response(doc.file_path, doc.filename)
