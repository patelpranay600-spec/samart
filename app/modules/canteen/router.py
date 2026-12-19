import jwt
from fastapi import APIRouter, Depends, HTTPException, Request
from sqlalchemy.orm import Session
from pydantic import BaseModel
from typing import List
from app import models
from app.database import get_db

router = APIRouter()

# Core security config (Shared with attendance)
SECRET_KEY = "samarth-super-secret-development-key"
ALGORITHM = "HS256"

# Pydantic Schemas for validation

class MenuItemCreate(BaseModel):
    name: str
    price: float
    category: str
    is_veg: bool
    image_url: str


class CartItem(BaseModel):
    id: int
    name: str
    price: float

class OrderRequest(BaseModel):
    items: List[CartItem]
    total_amount: float
    payment_method: str

# --- Endpoints ---

@router.get("/menu")
def get_menu(db: Session = Depends(get_db)):
    """Fetches the live menu directly from the separate Canteen database table."""
    items = db.query(models.MenuItem).all()
    
    # If the database is empty (first run), send a dummy menu to prevent a blank screen!
    if not items:
        return {
            "status": "success", 
            "menu": [
                {"id": 101, "name": "Masala Dosa", "price": 45.0, "category": "Breakfast", "is_veg": True},
                {"id": 102, "name": "Chicken Roll", "price": 80.0, "category": "Snacks", "is_veg": False},
                {"id": 103, "name": "Cold Coffee", "price": 35.0, "category": "Beverage", "is_veg": True}
            ]
        }
        
    return {"status": "success", "menu": items}

@router.post("/order")
def place_order(payload: OrderRequest, request: Request, db: Session = Depends(get_db)):
    """Securely processes a food order using the new database table."""
    
    # 1. Authenticate the student using their token
    auth_header = request.headers.get("Authorization")
    if not auth_header or not auth_header.startswith("Bearer "):
        raise HTTPException(status_code=401, detail="Please log in to order food.")
    
    token = auth_header.split(" ")[1]
    try:
        user_data = jwt.decode(token, SECRET_KEY, algorithms=[ALGORITHM])
        raw_id = user_data.get("sub") or user_data.get("user_id")
        student_id = int(raw_id)
    except Exception:
        raise HTTPException(status_code=401, detail="Session expired.")

    # 2. Save the order to the independent CanteenOrders table
    new_order = models.CanteenOrder(
        student_id=student_id,
        total_amount=payload.total_amount,
        payment_method=payload.payment_method,
        status="Sent to Kitchen"
    )
    
    db.add(new_order)
    db.commit()
    db.refresh(new_order)

    return {
        "status": "success", 
        "order_id": new_order.id, 
        "message": "Payment Successful! Order sent to kitchen."
    }

@router.get("/track/{order_id}")
def track_order(order_id: int, db: Session = Depends(get_db)):
    """Polls the database for the live status of the food."""
    order = db.query(models.CanteenOrder).filter(models.CanteenOrder.id == order_id).first()
    
    if not order:
        raise HTTPException(status_code=404, detail="Order not found.")
    
    return {"status": "success", "order_status": order.status}

    


@router.post("/admin/menu")
def add_menu_item(item: MenuItemCreate, db: Session = Depends(get_db)):
    """Allows Canteen Staff to add new items to the live menu."""
    new_item = models.MenuItem(
        name=item.name,
        price=item.price,
        category=item.category,
        is_veg=item.is_veg,
        image_url=item.image_url
    )
    db.add(new_item)
    db.commit()
    db.refresh(new_item)
    return {"status": "success", "message": f"{item.name} added to the menu!"}


# --- ADD THIS TO THE VERY BOTTOM OF canteen/router.py ---

# --- MAKE SURE IT SAYS @router.delete ---
@router.delete("/admin/menu/{item_id}")
def delete_menu_item(item_id: int, db: Session = Depends(get_db)):
    """Allows Canteen Staff to delete an item from the menu."""
    
    item = db.query(models.MenuItem).filter(models.MenuItem.id == item_id).first()
    
    if not item:
        raise HTTPException(status_code=404, detail="Item not found.")
    
    db.delete(item)
    db.commit()
    
    return {"status": "success", "message": "Item deleted successfully!"}