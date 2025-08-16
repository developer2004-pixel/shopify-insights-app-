from sqlalchemy import Column, Integer, String, Text, DateTime, Boolean, Float, JSON, ForeignKey
from sqlalchemy.ext.declarative import declarative_base
from sqlalchemy.orm import relationship
from sqlalchemy.sql import func

Base = declarative_base()


class Store(Base):
    __tablename__ = "stores"
    id = Column(Integer, primary_key=True, index=True)
    domain = Column(String(255), unique=True, index=True, nullable=False)
    brand_name = Column(String(255), nullable=True)
    logo_url = Column(String(500), nullable=True)
    description = Column(Text, nullable=True)
    founded_year = Column(Integer, nullable=True)
    country = Column(String(100), nullable=True)
    industry = Column(String(100), nullable=True)
    created_at = Column(DateTime(timezone=True), server_default=func.now())
    updated_at = Column(DateTime(timezone=True), onupdate=func.now())
    
    insights = relationship("StoreInsights", back_populates="store", uselist=False)
    competitors = relationship("Competitor", back_populates="main_store")


class StoreInsights(Base):
    __tablename__ = "store_insights"
    id = Column(Integer, primary_key=True, index=True)
    store_id = Column(Integer, ForeignKey("stores.id"), nullable=False)
    extracted_at = Column(DateTime(timezone=True), server_default=func.now())
    scraping_status = Column(String(50), default="completed")
    total_products = Column(Integer, default=0)
    hero_products_count = Column(Integer, default=0)
    policies_count = Column(Integer, default=0)
    faqs_count = Column(Integer, default=0)
    social_media_count = Column(Integer, default=0)
    contact_info_count = Column(Integer, default=0)
    
    store = relationship("Store", back_populates="insights")
    products = relationship("Product", back_populates="insights")
    policies = relationship("Policy", back_populates="insights")
    faqs = relationship("FAQ", back_populates="insights")
    social_media = relationship("SocialMedia", back_populates="insights")
    contact = relationship("Contact", back_populates="insights")
    important_links = relationship("ImportantLink", back_populates="insights")


class Product(Base):
    __tablename__ = "products"
    id = Column(Integer, primary_key=True, index=True)
    insights_id = Column(Integer, ForeignKey("store_insights.id"), nullable=False)
    product_id = Column(String(100), nullable=True)
    title = Column(String(500), nullable=False)
    description = Column(Text, nullable=True)
    price = Column(String(50), nullable=True)
    currency = Column(String(10), nullable=True)
    image_url = Column(String(500), nullable=True)
    product_url = Column(String(500), nullable=True)
    available = Column(Boolean, default=True)
    category = Column(String(100), nullable=True)
    vendor = Column(String(100), nullable=True)
    product_type = Column(String(100), nullable=True)
    tags = Column(JSON, nullable=True)
    variants = Column(JSON, nullable=True)
    
    insights = relationship("StoreInsights", back_populates="products")


class Policy(Base):
    __tablename__ = "policies"
    id = Column(Integer, primary_key=True, index=True)
    insights_id = Column(Integer, ForeignKey("store_insights.id"), nullable=False)
    policy_type = Column(String(50), nullable=False)
    content = Column(Text, nullable=True)
    url = Column(String(500), nullable=True)
    
    insights = relationship("StoreInsights", back_populates="policies")


class FAQ(Base):
    __tablename__ = "faqs"
    id = Column(Integer, primary_key=True, index=True)
    insights_id = Column(Integer, ForeignKey("store_insights.id"), nullable=False)
    question = Column(Text, nullable=False)
    answer = Column(Text, nullable=True)
    category = Column(String(100), nullable=True)
    
    insights = relationship("StoreInsights", back_populates="faqs")


class SocialMedia(Base):
    __tablename__ = "social_media"
    id = Column(Integer, primary_key=True, index=True)
    insights_id = Column(Integer, ForeignKey("store_insights.id"), nullable=False)
    platform = Column(String(50), nullable=False)
    handle = Column(String(100), nullable=True)
    url = Column(String(500), nullable=True)
    
    insights = relationship("StoreInsights", back_populates="social_media")


class Contact(Base):
    __tablename__ = "contact"
    id = Column(Integer, primary_key=True, index=True)
    insights_id = Column(Integer, ForeignKey("store_insights.id"), nullable=False)
    contact_type = Column(String(50), nullable=False)
    value = Column(String(500), nullable=True)
    
    insights = relationship("StoreInsights", back_populates="contact")


class ImportantLink(Base):
    __tablename__ = "important_links"
    id = Column(Integer, primary_key=True, index=True)
    insights_id = Column(Integer, ForeignKey("store_insights.id"), nullable=False)
    link_type = Column(String(50), nullable=False)
    url = Column(String(500), nullable=True)
    
    insights = relationship("StoreInsights", back_populates="important_links")


class Competitor(Base):
    __tablename__ = "competitors"
    id = Column(Integer, primary_key=True, index=True)
    main_store_id = Column(Integer, ForeignKey("stores.id"), nullable=False)
    domain = Column(String(255), nullable=False)
    brand_name = Column(String(255), nullable=True)
    similarity_score = Column(Float, nullable=True)
    analysis_date = Column(DateTime(timezone=True), server_default=func.now())
    
    main_store = relationship("Store", back_populates="competitors")
    insights = relationship("CompetitorInsights", back_populates="competitor", uselist=False)


class CompetitorInsights(Base):
    __tablename__ = "competitor_insights"
    id = Column(Integer, primary_key=True, index=True)
    competitor_id = Column(Integer, ForeignKey("competitors.id"), nullable=False)
    extracted_at = Column(DateTime(timezone=True), server_default=func.now())
    total_products = Column(Integer, default=0)
    policies_count = Column(Integer, default=0)
    faqs_count = Column(Integer, default=0)
    
    competitor = relationship("Competitor", back_populates="insights")
    products = relationship("CompetitorProduct", back_populates="insights")
    policies = relationship("CompetitorPolicy", back_populates="insights")
    faqs = relationship("CompetitorFAQ", back_populates="insights")


class CompetitorProduct(Base):
    __tablename__ = "competitor_products"
    id = Column(Integer, primary_key=True, index=True)
    insights_id = Column(Integer, ForeignKey("competitor_insights.id"), nullable=False)
    title = Column(String(500), nullable=False)
    price = Column(String(50), nullable=True)
    category = Column(String(100), nullable=True)
    
    insights = relationship("CompetitorInsights", back_populates="products")


class CompetitorPolicy(Base):
    __tablename__ = "competitor_policies"
    id = Column(Integer, primary_key=True, index=True)
    insights_id = Column(Integer, ForeignKey("competitor_insights.id"), nullable=False)
    policy_type = Column(String(50), nullable=False)
    content = Column(Text, nullable=True)
    
    insights = relationship("CompetitorInsights", back_populates="policies")


class CompetitorFAQ(Base):
    __tablename__ = "competitor_faqs"
    id = Column(Integer, primary_key=True, index=True)
    insights_id = Column(Integer, ForeignKey("competitor_insights.id"), nullable=False)
    question = Column(Text, nullable=False)
    answer = Column(Text, nullable=True)
    
    insights = relationship("CompetitorInsights", back_populates="faqs")
