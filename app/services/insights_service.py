import logging
from typing import Dict, Any, Optional
from sqlalchemy.orm import Session
from datetime import datetime

from app.models.database import Store, StoreInsights, Product, Policy, FAQ, SocialMedia, Contact, ImportantLink
from app.services.scraper_service import scraper_service

logger = logging.getLogger(__name__)


class InsightsService:
    def __init__(self):
        self.scraper = scraper_service
    
    async def fetch_store_insights(self, website_url: str, db: Session) -> Dict[str, Any]:
        try:
            domain = self._extract_domain(website_url)
            
            existing_store = db.query(Store).filter(Store.domain == domain).first()
            
            if existing_store:
                logger.info(f"Store {domain} already exists, updating insights...")
                store = existing_store
            else:
                logger.info(f"Creating new store record for {domain}")
                store = Store(domain=domain)
                db.add(store)
                db.flush()
            
            insights_data = await self.scraper.scrape_store_insights(website_url)
            
            store_insights = self._create_store_insights(store.id, insights_data, db)
            
            self._save_products(store_insights.id, insights_data.get('products', {}).get('catalog', []), db)
            self._save_policies(store_insights.id, insights_data.get('policies', {}), db)
            self._save_faqs(store_insights.id, insights_data.get('faqs', []), db)
            self._save_social_media(store_insights.id, insights_data.get('social_media', {}), db)
            self._save_contact(store_insights.id, insights_data.get('contact', {}), db)
            self._save_important_links(store_insights.id, insights_data.get('important_links', {}), db)
            
            db.commit()
            
            logger.info(f"Successfully saved insights for store {domain}")
            return insights_data
            
        except Exception as e:
            db.rollback()
            logger.error(f"Failed to fetch and save store insights: {e}")
            raise
    
    def get_store_insights(self, store_id: int, db: Session) -> Optional[Dict[str, Any]]:
        try:
            store = db.query(Store).filter(Store.id == store_id).first()
            if not store:
                return None
            
            store_insights = db.query(StoreInsights).filter(StoreInsights.store_id == store_id).first()
            if not store_insights:
                return None
            
            insights_data = {
                'store_info': {
                    'domain': store.domain,
                    'brand_name': store.brand_name,
                    'logo_url': store.logo_url,
                    'description': store.description
                },
                'products': {
                    'total_count': store_insights.total_products,
                    'hero_products': [],
                    'catalog': []
                },
                'policies': {},
                'faqs': [],
                'social_media': {},
                'contact': {
                    'emails': [],
                    'phone_numbers': []
                },
                'brand_context': '',
                'important_links': {}
            }
            
            products = db.query(Product).filter(Product.insights_id == store_insights.id).all()
            for product in products:
                product_data = {
                    'id': product.product_id,
                    'title': product.title,
                    'description': product.description,
                    'price': product.price,
                    'currency': product.currency,
                    'image_url': product.image_url,
                    'product_url': product.product_url,
                    'available': product.available,
                    'tags': product.tags,
                    'category': product.category,
                    'vendor': product.vendor,
                    'product_type': product.product_type,
                    'variants': product.variants
                }
                insights_data['products']['catalog'].append(product_data)
            
            policies = db.query(Policy).filter(Policy.insights_id == store_insights.id).all()
            for policy in policies:
                insights_data['policies'][policy.policy_type] = policy.content
            
            faqs = db.query(FAQ).filter(FAQ.insights_id == store_insights.id).all()
            for faq in faqs:
                insights_data['faqs'].append({
                    'question': faq.question,
                    'answer': faq.answer,
                    'category': faq.category
                })
            
            social_media = db.query(SocialMedia).filter(SocialMedia.insights_id == store_insights.id).all()
            for social in social_media:
                insights_data['social_media'][social.platform] = social.handle
            
            contact = db.query(Contact).filter(Contact.insights_id == store_insights.id).all()
            for contact_item in contact:
                if contact_item.contact_type == 'email':
                    insights_data['contact']['emails'].append(contact_item.value)
                elif contact_item.contact_type == 'phone':
                    insights_data['contact']['phone_numbers'].append(contact_item.value)
            
            important_links = db.query(ImportantLink).filter(ImportantLink.insights_id == store_insights.id).all()
            for link in important_links:
                insights_data['important_links'][link.link_type] = link.url
            
            return insights_data
            
        except Exception as e:
            logger.error(f"Failed to retrieve store insights: {e}")
            return None
    
    def _extract_domain(self, website_url: str) -> str:
        from urllib.parse import urlparse
        parsed = urlparse(website_url)
        return parsed.netloc.lower()
    
    def _create_store_insights(self, store_id: int, insights_data: Dict[str, Any], db: Session) -> StoreInsights:
        products = insights_data.get('products', {})
        
        store_insights = StoreInsights(
            store_id=store_id,
            total_products=products.get('total_count', 0),
            hero_products_count=len(products.get('hero_products', [])),
            policies_count=len(insights_data.get('policies', {})),
            faqs_count=len(insights_data.get('faqs', [])),
            social_media_count=len(insights_data.get('social_media', {})),
            contact_info_count=len(insights_data.get('contact', {}).get('emails', [])) + 
                              len(insights_data.get('contact', {}).get('phone_numbers', []))
        )
        
        db.add(store_insights)
        db.flush()
        return store_insights
    
    def _save_products(self, insights_id: int, products: list, db: Session):
        for product_data in products:
            product = Product(
                insights_id=insights_id,
                product_id=product_data.get('id'),
                title=product_data.get('title', ''),
                description=product_data.get('description'),
                price=product_data.get('price'),
                currency=product_data.get('currency'),
                image_url=product_data.get('image_url'),
                product_url=product_data.get('product_url'),
                available=product_data.get('available', True),
                tags=product_data.get('tags'),
                category=product_data.get('category'),
                vendor=product_data.get('vendor'),
                product_type=product_data.get('product_type'),
                variants=product_data.get('variants')
            )
            db.add(product)
    
    def _save_policies(self, insights_id: int, policies: Dict[str, str], db: Session):
        for policy_type, content in policies.items():
            if content:
                policy = Policy(
                    insights_id=insights_id,
                    policy_type=policy_type,
                    content=content
                )
                db.add(policy)
    
    def _save_faqs(self, insights_id: int, faqs: list, db: Session):
        for faq_data in faqs:
            faq = FAQ(
                insights_id=insights_id,
                question=faq_data.get('question', ''),
                answer=faq_data.get('answer'),
                category=faq_data.get('category')
            )
            db.add(faq)
    
    def _save_social_media(self, insights_id: int, social_media: Dict[str, str], db: Session):
        for platform, handle in social_media.items():
            if handle:
                social = SocialMedia(
                    insights_id=insights_id,
                    platform=platform,
                    handle=handle
                )
                db.add(social)
    
    def _save_contact(self, insights_id: int, contact: Dict[str, Any], db: Session):
        for email in contact.get('emails', []):
            contact_item = Contact(
                insights_id=insights_id,
                contact_type='email',
                value=email
            )
            db.add(contact_item)
        
        for phone in contact.get('phone_numbers', []):
            contact_item = Contact(
                insights_id=insights_id,
                contact_type='phone',
                value=phone
            )
            db.add(contact_item)
    
    def _save_important_links(self, insights_id: int, important_links: Dict[str, str], db: Session):
        for link_type, url in important_links.items():
            if url:
                link = ImportantLink(
                    insights_id=insights_id,
                    link_type=link_type,
                    url=url
                )
                db.add(link)


insights_service = InsightsService()
