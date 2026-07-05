from fastapi import FastAPI, HTTPException, Query
from pydantic import BaseModel, Field
from typing import Optional
from enum import Enum
import uvicorn

app = FastAPI()

carriers = [
    {"id": 1, "code": "GHN", "name": "Giao Hang Nhanh", "max_weight_capacity": 5000, "status": "ACTIVE"},
    {"id": 2, "code": "GHTK", "name": "Giao Hang Tiet Kiem", "max_weight_capacity": 3000, "status": "ACTIVE"},
    {"id": 3, "code": "VTP", "name": "Viettel Post", "max_weight_capacity": 10000, "status": "SUSPENDED"}
]

shipments = [
    {
        "id": 1,
        "carrier_id": 1,
        "order_reference": "ORD-2026-001",
        "total_weight": 4200,
        "dispatch_date": "2026-07-01",
        "shift": "MORNING"
    }
]

class StatusEnum(str, Enum):
    ACTIVE = "ACTIVE"
    INACTIVE = "INACTIVE"
    SUSPENDED = "SUSPENDED"

class ShiftEnum(str, Enum):
    MORNING = "MORNING"
    AFTERNOON = "AFTERNOON"
    NIGHT = "NIGHT"

class CarrierBase(BaseModel):
    code: str
    name: str = Field(..., min_length=3)
    max_weight_capacity: int = Field(..., gt=0)
    status: StatusEnum

class CarrierResponse(CarrierBase):
    id: int

class ShipmentBase(BaseModel):
    carrier_id: int
    order_reference: str
    total_weight: int = Field(..., gt=0)
    dispatch_date: str
    shift: ShiftEnum

class ShipmentResponse(ShipmentBase):
    id: int

@app.post("/carriers", response_model=CarrierResponse)
def create_carrier(carrier: CarrierBase):
    if any(c["code"] == carrier.code for c in carriers):
        raise HTTPException(status_code=400, detail="Mã code đã tồn tại")
    
    new_id = max([c["id"] for c in carriers], default=0) + 1
    new_carrier = carrier.dict()
    new_carrier["id"] = new_id
    new_carrier["status"] = new_carrier["status"].value
    carriers.append(new_carrier)
    return new_carrier

@app.get("/carriers")
def get_carriers(
    keyword: Optional[str] = Query(None),
    status: Optional[StatusEnum] = Query(None),
    min_weight: Optional[int] = Query(None)
):
    result = []
    for c in carriers:
        match = True
        if keyword:
            if keyword.lower() not in c["code"].lower() and keyword.lower() not in c["name"].lower():
                match = False
        if status and c["status"] != status.value:
            match = False
        if min_weight is not None and c["max_weight_capacity"] < min_weight:
            match = False
        
        if match:
            result.append(c)
    return result

@app.get("/carriers/{carrier_id}")
def get_carrier(carrier_id: int):
    carrier = next((c for c in carriers if c["id"] == carrier_id), None)
    if not carrier:
        raise HTTPException(status_code=404, detail="Carrier not found")
    return carrier

@app.put("/carriers/{carrier_id}", response_model=CarrierResponse)
def update_carrier(carrier_id: int, carrier_update: CarrierBase):
    carrier_idx = next((i for i, c in enumerate(carriers) if c["id"] == carrier_id), None)
    if carrier_idx is None:
        raise HTTPException(status_code=404, detail="Carrier not found")
    
    if any(c["code"] == carrier_update.code and c["id"] != carrier_id for c in carriers):
        raise HTTPException(status_code=400, detail="Mã code đã tồn tại ở đối tác khác")
    
    updated_data = carrier_update.dict()
    updated_data["id"] = carrier_id
    updated_data["status"] = updated_data["status"].value
    carriers[carrier_idx] = updated_data
    return updated_data

@app.delete("/carriers/{carrier_id}")
def delete_carrier(carrier_id: int):
    carrier_idx = next((i for i, c in enumerate(carriers) if c["id"] == carrier_id), None)
    if carrier_idx is None:
        raise HTTPException(status_code=404, detail="Carrier not found")
    
    carriers.pop(carrier_idx)
    return {"detail": "Xóa thành công"}

@app.post("/shipments", response_model=ShipmentResponse)
def create_shipment(shipment: ShipmentBase):
    carrier = next((c for c in carriers if c["id"] == shipment.carrier_id), None)
    
    if not carrier:
        raise HTTPException(status_code=400, detail="Carrier ID không hợp lệ")
    if carrier["status"] != StatusEnum.ACTIVE.value:
        raise HTTPException(status_code=400, detail="Đối tác vận chuyển không ở trạng thái ACTIVE")
    if shipment.total_weight > carrier["max_weight_capacity"]:
        raise HTTPException(status_code=400, detail="Khối lượng vượt quá năng lực vận chuyển tối đa")
    
    for s in shipments:
        if (s["carrier_id"] == shipment.carrier_id and 
            s["dispatch_date"] == shipment.dispatch_date and 
            s["shift"] == shipment.shift.value):
            raise HTTPException(status_code=400, detail="Đối tác đã được xếp lịch trùng ca trong ngày này")

    new_id = max([s["id"] for s in shipments], default=0) + 1
    new_shipment = shipment.dict()
    new_shipment["id"] = new_id
    new_shipment["shift"] = new_shipment["shift"].value
    shipments.append(new_shipment)
    return new_shipment

@app.get("/shipments")
def get_shipments():
    return shipments

if __name__ == "__main__":
    uvicorn.run(app, host="127.0.0.1", port=8000)