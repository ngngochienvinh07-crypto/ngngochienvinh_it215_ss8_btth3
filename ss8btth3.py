from fastapi import FastAPI, HTTPException, Query, Response
from pydantic import BaseModel
from typing import Optional


app = FastAPI()


# 2. "GIA LAP" CO SO DU LIEU BANG BIEN TRONG BO NHO (list)
#    (Vi day la bai tap hoc, chua dung database that)
desks = [
    {"id": 1, "desk_number": "DSK-A-01", "zone": "Zone A - Quiet Space",
     "price_per_day": 150000.0, "status": "AVAILABLE"},
    {"id": 2, "desk_number": "DSK-B-02", "zone": "Zone B - Creative",
     "price_per_day": 200000.0, "status": "AVAILABLE"},
    {"id": 3, "desk_number": "DSK-C-03", "zone": "Zone C - Panoramic",
     "price_per_day": 250000.0, "status": "MAINTENANCE"},
]

bookings = [
    {
        "id": 1,
        "desk_id": 1,
        "customer_name": "Nguyen Van A",
        "booking_date": "2026-07-01",
        "payment_status": "PAID",
    }
]

# Bien de tu tang id moi khi tao desk moi
next_desk_id = 4

# Danh sach cac trang thai hop le cua ban lam viec
VALID_DESK_STATUS = ["AVAILABLE", "UNAVAILABLE", "MAINTENANCE"]

# Danh sach cac trang thai thanh toan hop le cua booking
VALID_PAYMENT_STATUS = ["PENDING", "PAID", "CANCELLED"]


# 3. DINH NGHIA CAC MODEL DU LIEU (PYDANTIC)
#    Dung de FastAPI tu kiem tra kieu du lieu dau vao (validation co ban)

class DeskCreate(BaseModel):
    desk_number: str
    zone: str
    price_per_day: float
    status: str


class DeskUpdate(BaseModel):
    desk_number: Optional[str] = None
    zone: Optional[str] = None
    price_per_day: Optional[float] = None
    status: Optional[str] = None


class BookingCreate(BaseModel):
    desk_id: int
    customer_name: str
    booking_date: str
    payment_status: str


# 4. CAC HAM HO TRO (HELPER FUNCTIONS)
#    Tach rieng ra de code trong API endpoint ngan gon, de doc hon

def find_desk_by_id(desk_id: int):

    for desk in desks:
        if desk["id"] == desk_id:
            return desk
    return None


def validate_desk_data(desk_number: str, zone: str, price_per_day: float,
                        status: str, current_desk_id: Optional[int] = None):

    # 1. price_per_day phai la so (int hoac float) va > 0
    if not isinstance(price_per_day, (int, float)) or isinstance(price_per_day, bool):
        raise HTTPException(
            status_code=400,
            detail="price_per_day phai la kieu so thuc"
        )
    if price_per_day <= 0:
        raise HTTPException(
            status_code=400,
            detail="price_per_day phai lon hon 0"
        )

    # 2. status phai nam trong danh sach hop le
    if status not in VALID_DESK_STATUS:
        raise HTTPException(
            status_code=400,
            detail=f"status phai la mot trong: {VALID_DESK_STATUS}"
        )

    # 3. desk_number khong duoc trung voi desk khac trong he thong
    for desk in desks:
        # Bo qua chinh no khi dang update
        if current_desk_id is not None and desk["id"] == current_desk_id:
            continue
        if desk["desk_number"] == desk_number:
            raise HTTPException(
                status_code=400,
                detail="desk_number da ton tai, khong duoc trung lap"
            )


def get_next_booking_id():

    if len(bookings) == 0:
        return 1
    all_ids = [booking["id"] for booking in bookings]
    return max(all_ids) + 1


# 5. API CHO BAN LAM VIEC (DESKS)

@app.post("/desks", status_code=201)
def create_desk(data: DeskCreate):

    global next_desk_id

    # Kiem tra du lieu dau vao co hop le khong
    validate_desk_data(
        desk_number=data.desk_number,
        zone=data.zone,
        price_per_day=data.price_per_day,
        status=data.status,
    )

    # Tao desk moi va them vao danh sach
    new_desk = {
        "id": next_desk_id,
        "desk_number": data.desk_number,
        "zone": data.zone,
        "price_per_day": data.price_per_day,
        "status": data.status,
    }
    desks.append(new_desk)
    next_desk_id += 1

    return new_desk


@app.get("/desks")
def get_desks(
    zone_keyword: Optional[str] = Query(None, description="Tim kiem theo truong zone"),
    max_price: Optional[float] = Query(None, description="Gia thue toi da moi ngay"),
    status: Optional[str] = Query(None, description="Loc chinh xac theo trang thai"),
):

    result = desks

    # Tim kiem theo zone (khong phan biet chu hoa/thuong)
    if zone_keyword:
        keyword_lower = zone_keyword.lower()
        result = [desk for desk in result if keyword_lower in desk["zone"].lower()]

    # Loc theo gia toi da
    if max_price is not None:
        result = [desk for desk in result if desk["price_per_day"] <= max_price]

    # Loc chinh xac theo status
    if status:
        result = [desk for desk in result if desk["status"] == status]

    return result


@app.get("/desks/{desk_id}")
def get_desk_detail(desk_id: int):

    desk = find_desk_by_id(desk_id)
    if desk is None:
        raise HTTPException(status_code=404, detail="Desk not found")
    return desk


@app.put("/desks/{desk_id}")
def update_desk(desk_id: int, data: DeskUpdate):

    desk = find_desk_by_id(desk_id)
    if desk is None:
        raise HTTPException(status_code=404, detail="Desk not found")

    # Neu nguoi dung khong gui field nao thi giu nguyen gia tri cu
    new_desk_number = data.desk_number if data.desk_number is not None else desk["desk_number"]
    new_zone = data.zone if data.zone is not None else desk["zone"]
    new_price_per_day = data.price_per_day if data.price_per_day is not None else desk["price_per_day"]
    new_status = data.status if data.status is not None else desk["status"]

    # Kiem tra lai du lieu sau khi gop, bo qua desk hien tai khi check trung desk_number
    validate_desk_data(
        desk_number=new_desk_number,
        zone=new_zone,
        price_per_day=new_price_per_day,
        status=new_status,
        current_desk_id=desk_id,
    )

    # Cap nhat lai du lieu (giu nguyen id cu)
    desk["desk_number"] = new_desk_number
    desk["zone"] = new_zone
    desk["price_per_day"] = new_price_per_day
    desk["status"] = new_status

    return desk


@app.delete("/desks/{desk_id}", status_code=204)
def delete_desk(desk_id: int):
    """Xoa ban lam viec khoi he thong. Tra ve 204 No Content, khong kem body."""
    desk = find_desk_by_id(desk_id)
    if desk is None:
        raise HTTPException(status_code=404, detail="Desk not found")

    desks.remove(desk)

    # Voi status_code 204, khong duoc phep tra ve body du lieu
    # Response(status_code=204) giup FastAPI khong tu dong tra body rong dang JSON "null"
    return Response(status_code=204)


# 6. API CHO DAT CHO (BOOKINGS)

@app.post("/bookings", status_code=201)
def create_booking(data: BookingCreate):

    # 1. desk_id phai ton tai trong danh sach desks
    desk = find_desk_by_id(data.desk_id)
    if desk is None:
        raise HTTPException(status_code=404, detail="Desk not found")

    # 2. Ban phai dang o trang thai AVAILABLE
    if desk["status"] != "AVAILABLE":
        raise HTTPException(
            status_code=400,
            detail="Ban lam viec khong o trang thai AVAILABLE, khong the dat cho"
        )

    # 3. Kiem tra trung lich (overbooking): cung desk_id va cung booking_date
    for booking in bookings:
        if booking["desk_id"] == data.desk_id and booking["booking_date"] == data.booking_date:
            raise HTTPException(
                status_code=400,
                detail="Vi tri ban nay da co nguoi dat trong ngay nay"
            )

    # 4. payment_status phai nam trong danh sach hop le
    if data.payment_status not in VALID_PAYMENT_STATUS:
        raise HTTPException(
            status_code=400,
            detail=f"payment_status phai la mot trong: {VALID_PAYMENT_STATUS}"
        )

    # Neu tat ca dieu kien deu hop le -> tao booking moi
    # id moi duoc sinh theo cong thuc max(id) + 1
    new_booking = {
        "id": get_next_booking_id(),
        "desk_id": data.desk_id,
        "customer_name": data.customer_name,
        "booking_date": data.booking_date,
        "payment_status": data.payment_status,
    }
    bookings.append(new_booking)

    return new_booking


@app.get("/bookings")
def get_bookings():
    return bookings