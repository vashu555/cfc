from sqlalchemy import Boolean, Column, Integer, String, Float, ForeignKey, DateTime, Text
from sqlalchemy.orm import relationship
from app.db.session import Base
import datetime

class User(Base):
    __tablename__ = "users"
    id = Column(Integer, primary_key=True, index=True)
    identifier = Column(String, unique=True, index=True)  # login/email identifier
    first_name = Column(String, nullable=True)
    last_name = Column(String, nullable=True)
    phone_number = Column(String, unique=True, index=True, nullable=True)
    role = Column(String) # 'introducer', 'customer'
    is_customer = Column(Boolean, default=False)
    is_introducer = Column(Boolean, default=False)
    default_dashboard = Column(String, default="customer")
    referral_code = Column(String, unique=True, index=True, nullable=True)
    aum = Column(Float, default=0.0)
    commission_rate = Column(Float, default=0.0) 
    
    # FIX: Explicitly link leads to the introducer_id column
    leads = relationship(
        "Lead", 
        back_populates="introducer",
        foreign_keys="Lead.introducer_id"
    )

class Lead(Base):
    __tablename__ = "leads"
    id = Column(Integer, primary_key=True, index=True)
    introducer_id = Column(Integer, ForeignKey("users.id"))
    customer_id = Column(Integer, ForeignKey("users.id"), nullable=True) # Linked after signup
    first_name = Column(String, nullable=True)
    last_name = Column(String, nullable=True)
    email = Column(String, index=True, nullable=True)
    phone_number = Column(String, nullable=True)
    remarks = Column(Text, nullable=True)
    status = Column(String, default="registered") # 'registered' or 'converted'
    date = Column(DateTime, default=datetime.datetime.utcnow)
    
    # FIX: Explicitly link back using the introducer_id
    introducer = relationship(
        "User", 
        back_populates="leads",
        foreign_keys=[introducer_id]
    )
