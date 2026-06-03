from fastapi import APIRouter, HTTPException
from core.taxonomy import TAXONOMY

router = APIRouter(prefix="/meta", tags=["meta"])

@router.get("/taxonomy")
def get_taxonomy():
    return TAXONOMY

@router.get("/taxonomy/{product}/{platform}")
def get_platform_taxonomy(product: str, platform: str):
    if product not in TAXONOMY:
        raise HTTPException(status_code=404, detail=f"Product {product} not found")
    
    platforms = TAXONOMY[product].get("platforms", {})
    if platform not in platforms:
        raise HTTPException(status_code=404, detail=f"Platform {platform} not found for product {product}")
    
    details = platforms[platform]
    return {
        "sub_products": details["sub_products"] if details["sub_products"] else None,
        "solutions": details["solutions"] if details["solutions"] else None
    }
