from pydantic import BaseModel, HttpUrl, Field, validator
from enum import Enum
from typing import List, Dict, Any, Optional


class ScrapingStatus(str, Enum):
    PENDING = "pending"
    IN_PROGRESS = "in_progress"
    COMPLETED = "completed"
    FAILED = "failed"


class ProductSchema(BaseModel):
    id: Optional[str] = None
    title: str
    description: Optional[str] = None
    price: Optional[str] = None
    currency: Optional[str] = None
    image_url: Optional[HttpUrl] = None
    product_url: Optional[HttpUrl] = None
    available: Optional[bool] = None
    tags: Optional[List[str]] = None
    category: Optional[str] = None
    vendor: Optional[str] = None
    product_type: Optional[str] = None
    variants: Optional[List[Dict[str, Any]]] = None


class PolicySchema(BaseModel):
    privacy_policy: Optional[str] = None
    return_policy: Optional[str] = None
    refund_policy: Optional[str] = None
    shipping_policy: Optional[str] = None
    terms_of_service: Optional[str] = None


class FAQSchema(BaseModel):
    question: str
    answer: str
    category: Optional[str] = None


class SocialMediaSchema(BaseModel):
    instagram: Optional[str] = None
    facebook: Optional[str] = None
    twitter: Optional[str] = None
    tiktok: Optional[str] = None
    youtube: Optional[str] = None
    linkedin: Optional[str] = None
    pinterest: Optional[str] = None


class ContactSchema(BaseModel):
    emails: List[str] = []
    phone_numbers: List[str] = []
    addresses: List[str] = []
    contact_form_url: Optional[HttpUrl] = None


class ImportantLinkSchema(BaseModel):
    order_tracking: Optional[HttpUrl] = None
    contact_us: Optional[HttpUrl] = None
    blog: Optional[HttpUrl] = None
    about_us: Optional[HttpUrl] = None
    help_center: Optional[HttpUrl] = None
    size_guide: Optional[HttpUrl] = None
    shipping_info: Optional[HttpUrl] = None


class StoreInfoSchema(BaseModel):
    domain: str
    brand_name: Optional[str] = None
    logo_url: Optional[HttpUrl] = None
    description: Optional[str] = None


class ProductsInsightsSchema(BaseModel):
    total_count: int = 0
    hero_products: List[ProductSchema] = []
    catalog: List[ProductSchema] = []


class StoreInsightsSchema(BaseModel):
    store_info: StoreInfoSchema
    products: ProductsInsightsSchema
    policies: PolicySchema
    faqs: List[FAQSchema] = []
    social_media: SocialMediaSchema
    contact: ContactSchema
    brand_context: str = ""
    important_links: ImportantLinkSchema
    extracted_at: Optional[str] = None
    scraping_status: ScrapingStatus = ScrapingStatus.PENDING


class CompetitorSchema(BaseModel):
    domain: str
    brand_name: Optional[str] = None
    similarity_score: Optional[float] = None


class CompetitorAnalysisSchema(BaseModel):
    main_store: str
    competitors: List[CompetitorSchema] = []


class FetchInsightsRequest(BaseModel):
    website_url: HttpUrl = Field(..., description="Shopify store website URL")
    
    @validator('website_url')
    def validate_shopify_url(cls, v):
        try:
            if hasattr(v, 'scheme') and hasattr(v, 'netloc'):
                if not v.scheme or not v.netloc:
                    raise ValueError("Invalid website URL")
            else:
                if not str(v).startswith(('http://', 'https://')):
                    raise ValueError("Invalid website URL")
            return v
        except Exception:
            raise ValueError("Invalid website URL")


class CompetitorAnalysisRequest(BaseModel):
    website_url: HttpUrl = Field(..., description="Website URL for competitor analysis")
    max_competitors: int = Field(5, ge=1, le=20, description="Maximum number of competitors to analyze")


class BaseResponse(BaseModel):
    success: bool
    message: str
    timestamp: str = "2024-01-15T10:30:00Z"


class InsightsResponse(BaseResponse):
    data: StoreInsightsSchema


class CompetitorResponse(BaseResponse):
    data: CompetitorAnalysisSchema


class ErrorResponse(BaseResponse):
    error_code: str
    details: Optional[Dict[str, Any]] = None
