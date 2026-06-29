import os
import time
from contextlib import asynccontextmanager

from fastapi import FastAPI, HTTPException
from pydantic import BaseModel, Field
from sqlalchemy import Column, Float, Integer, String, create_engine, text
from sqlalchemy.orm import declarative_base, sessionmaker

# Đọc thông tin kết nối PostgreSQL từ biến môi trường (K8s inject khi deploy)
DB_HOST = os.getenv("POSTGRES_HOST", "postgres-service")
DB_USER = os.getenv("POSTGRES_USER", "postgres")
DB_PASS = os.getenv("POSTGRES_PASSWORD", "postgres")
DB_NAME = os.getenv("POSTGRES_DB", "mobilestore")

DATABASE_URL = f"postgresql://{DB_USER}:{DB_PASS}@{DB_HOST}:5432/{DB_NAME}"

engine = create_engine(DATABASE_URL, pool_pre_ping=True)
SessionLocal = sessionmaker(bind=engine, autoflush=False, autocommit=False)
Base = declarative_base()


class Phone(Base):
    __tablename__ = "phones"

    id = Column(Integer, primary_key=True, index=True)
    name = Column(String(100), nullable=False)
    brand = Column(String(50), nullable=False)
    price = Column(Float, nullable=False)
    stock = Column(Integer, nullable=False, default=0)


class PhoneCreate(BaseModel):
    name: str = Field(..., min_length=1, max_length=100)
    brand: str = Field(..., min_length=1, max_length=50)
    price: float = Field(..., ge=0)
    stock: int = Field(..., ge=0)


class PhoneUpdate(BaseModel):
    name: str = Field(..., min_length=1, max_length=100)
    brand: str = Field(..., min_length=1, max_length=50)
    price: float = Field(..., ge=0)
    stock: int = Field(..., ge=0)


class PhoneOut(BaseModel):
    id: int
    name: str
    brand: str
    price: float
    stock: int

    model_config = {"from_attributes": True}


@asynccontextmanager
async def lifespan(app: FastAPI):
    # Tự động tạo bảng phones nếu chưa tồn tại
    Base.metadata.create_all(bind=engine)
    yield


app = FastAPI(title="Mobile Store API", lifespan=lifespan)


@app.get("/healthz")
def healthz():
    """Liveness probe: chỉ cần process còn sống."""
    return {"status": "ok"}


@app.get("/readyz")
def readyz():
    """Readiness probe: ping database trước khi nhận traffic."""
    try:
        with engine.connect() as conn:
            conn.execute(text("SELECT 1"))
    except Exception as exc:
        raise HTTPException(status_code=503, detail=f"database not ready: {exc}")
    return {"status": "ok"}


@app.get("/api/phones", response_model=list[PhoneOut])
def list_phones():
    with SessionLocal() as db:
        return db.query(Phone).order_by(Phone.id).all()


@app.get("/api/phones/{phone_id}", response_model=PhoneOut)
def get_phone(phone_id: int):
    with SessionLocal() as db:
        phone = db.get(Phone, phone_id)
        if not phone:
            raise HTTPException(status_code=404, detail="phone not found")
        return phone


@app.post("/api/phones", response_model=PhoneOut, status_code=201)
def create_phone(data: PhoneCreate):
    with SessionLocal() as db:
        phone = Phone(**data.model_dump())
        db.add(phone)
        db.commit()
        db.refresh(phone)
        return phone


@app.put("/api/phones/{phone_id}", response_model=PhoneOut)
def update_phone(phone_id: int, data: PhoneUpdate):
    with SessionLocal() as db:
        phone = db.get(Phone, phone_id)
        if not phone:
            raise HTTPException(status_code=404, detail="phone not found")
        for key, value in data.model_dump().items():
            setattr(phone, key, value)
        db.commit()
        db.refresh(phone)
        return phone


@app.delete("/api/phones/{phone_id}", status_code=204)
def delete_phone(phone_id: int):
    with SessionLocal() as db:
        phone = db.get(Phone, phone_id)
        if not phone:
            raise HTTPException(status_code=404, detail="phone not found")
        db.delete(phone)
        db.commit()


@app.get("/api/stress")
def stress_cpu():
    """
    Route test HPA: vòng lặp tính toán vô nghĩa vắt CPU ~5 giây.
    Gọi nhiều request đồng thời để kích hoạt auto-scale.
    """
    end_time = time.time() + 5
    result = 0
    while time.time() < end_time:
        # Phép tính lặp liên tục để tăng tải CPU
        result += sum(i * i for i in range(5000))
    return {"status": "done", "result": result}
