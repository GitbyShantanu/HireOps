from datetime import datetime
from sqlalchemy import String, Integer, DateTime, func
from sqlalchemy.orm import Mapped, mapped_column
from src.database import Base 

class Employee(Base): 
    __tablename__ = "employees" 

    id: Mapped[int] = mapped_column(Integer,primary_key=True) 
    
    name: Mapped[str] = mapped_column(String(80), nullable=False)
    
    email: Mapped[str] = mapped_column(String(120), unique=True, nullable=False)
    
    password_hash: Mapped[str] = mapped_column(String(255), nullable=False)
    
    role: Mapped[str] = mapped_column(String(20), nullable=False) 
    
    department: Mapped[str] = mapped_column(String(40), nullable=False)
    
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        # server_default=func.now() mhanje Python nahi tar PostgreSQL swataha row INSERT hotana current time (DEFAULT NOW()) set karto; direct SQL ne row takli tari time auto save hoto.
        server_default=func.now(), 
        nullable=False  
    )