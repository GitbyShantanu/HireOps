from datetime import datetime
from sqlalchemy import Integer, String, DateTime, func 
from sqlalchemy.orm import Mapped, mapped_column 
from src.database import Base 


class Candidate(Base): 
    __tablename__ = "candidates" 

    id: Mapped[int] = mapped_column(Integer, primary_key=True) 
    
    first_name: Mapped[str] = mapped_column(String(50), nullable=False)
    
    middle_name: Mapped[str | None] = mapped_column(String(50), nullable=True)
    
    last_name: Mapped[str] = mapped_column(String(50), nullable=False) 
    
    email: Mapped[str] = mapped_column(String(120), unique=True, nullable=False) 
    
    role: Mapped[str] = mapped_column(String(80), nullable=False) 
    
    department: Mapped[str] = mapped_column(String(50), nullable=False) 
    
    status: Mapped[str] = mapped_column(String(20), default="INVITED", nullable=False)
    
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), 
        server_default=func.now(),
        nullable=False 
    )
    
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        server_default=func.now(),
        onupdate=func.now(), 
        nullable=False
    )
