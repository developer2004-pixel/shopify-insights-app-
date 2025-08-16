import logging
from typing import Dict, Any, List, Optional
from sqlalchemy.orm import Session
import requests
from bs4 import BeautifulSoup
import re

from app.models.database import Store, Competitor, CompetitorInsights
from app.services.scraper_service import scraper_service

logger = logging.getLogger(__name__)


class CompetitorService:
    def __init__(self):
        self.scraper = scraper_service
    
    async def analyze_competitors(self, website_url: str, max_competitors: int = 5, db: Session = None) -> Dict[str, Any]:
        try:
            domain = self._extract_domain(website_url)
            
            competitors = await self._find_competitors(domain, max_competitors)
            
            competitor_analysis = {
                'main_store': domain,
                'competitors': []
            }
            
            for competitor_domain in competitors:
                competitor_data = await self._analyze_competitor(competitor_domain)
                if competitor_data:
                    competitor_analysis['competitors'].append(competitor_data)
                    
                    if db:
                        self._save_competitor_to_db(domain, competitor_data, db)
            
            if db:
                db.commit()
            
            return competitor_analysis
            
        except Exception as e:
            logger.error(f"Failed to analyze competitors: {e}")
            if db:
                db.rollback()
            raise
    
    def get_competitor_analysis(self, store_id: int, db: Session) -> Optional[Dict[str, Any]]:
        try:
            store = db.query(Store).filter(Store.id == store_id).first()
            if not store:
                return None
            
            competitors = db.query(Competitor).filter(Competitor.main_store_id == store_id).all()
            
            competitor_analysis = {
                'main_store': store.domain,
                'competitors': []
            }
            
            for competitor in competitors:
                competitor_data = {
                    'domain': competitor.domain,
                    'brand_name': competitor.brand_name,
                    'similarity_score': competitor.similarity_score
                }
                
                insights = db.query(CompetitorInsights).filter(CompetitorInsights.competitor_id == competitor.id).first()
                if insights:
                    competitor_data['insights'] = {
                        'total_products': insights.total_products,
                        'policies_count': insights.policies_count,
                        'faqs_count': insights.faqs_count
                    }
                
                competitor_analysis['competitors'].append(competitor_data)
            
            return competitor_analysis
            
        except Exception as e:
            logger.error(f"Failed to retrieve competitor analysis: {e}")
            return None
    
    async def _find_competitors(self, domain: str, max_competitors: int) -> List[str]:
        competitors = []
        
        try:
            search_terms = self._generate_search_terms(domain)
            
            for term in search_terms:
                if len(competitors) >= max_competitors:
                    break
                
                search_results = await self._search_competitors(term)
                for result in search_results:
                    if result not in competitors and result != domain:
                        competitors.append(result)
                        if len(competitors) >= max_competitors:
                            break
        
        except Exception as e:
            logger.warning(f"Failed to find competitors automatically: {e}")
            competitors = self._get_fallback_competitors(domain)
        
        return competitors[:max_competitors]
    
    def _generate_search_terms(self, domain: str) -> List[str]:
        domain_parts = domain.split('.')
        brand_name = domain_parts[0] if domain_parts else domain
        
        terms = [
            f"{brand_name} competitors",
            f"{brand_name} alternative",
            f"similar to {brand_name}",
            f"brands like {brand_name}"
        ]
        
        return terms
    
    async def _search_competitors(self, search_term: str) -> List[str]:
        try:
            search_url = f"https://www.google.com/search?q={search_term}"
            headers = {
                'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36'
            }
            
            response = requests.get(search_url, headers=headers, timeout=10)
            response.raise_for_status()
            
            soup = BeautifulSoup(response.content, 'html.parser')
            links = soup.find_all('a', href=True)
            
            domains = []
            for link in links:
                href = link['href']
                if href.startswith('/url?q='):
                    url = href.split('/url?q=')[1].split('&')[0]
                    domain = self._extract_domain_from_url(url)
                    if domain and self._is_valid_competitor_domain(domain):
                        domains.append(domain)
            
            return list(set(domains))
            
        except Exception as e:
            logger.warning(f"Failed to search for competitors: {e}")
            return []
    
    def _extract_domain_from_url(self, url: str) -> Optional[str]:
        try:
            if url.startswith('http'):
                from urllib.parse import urlparse
                parsed = urlparse(url)
                return parsed.netloc.lower()
        except Exception:
            pass
        return None
    
    def _is_valid_competitor_domain(self, domain: str) -> bool:
        invalid_patterns = [
            'google.com',
            'facebook.com',
            'youtube.com',
            'amazon.com',
            'wikipedia.org'
        ]
        
        return not any(pattern in domain for pattern in invalid_patterns)
    
    def _get_fallback_competitors(self, domain: str) -> List[str]:
        fallback_competitors = {
            'memy.co.in': ['bewakoof.com', 'roadster.in', 'puma.com'],
            'bewakoof.com': ['memy.co.in', 'roadster.in', 'puma.com'],
            'roadster.in': ['memy.co.in', 'bewakoof.com', 'puma.com']
        }
        
        return fallback_competitors.get(domain, ['example1.com', 'example2.com', 'example3.com'])
    
    async def _analyze_competitor(self, competitor_domain: str) -> Optional[Dict[str, Any]]:
        try:
            competitor_url = f"https://{competitor_domain}"
            
            basic_info = await self._get_basic_competitor_info(competitor_url)
            
            competitor_data = {
                'domain': competitor_domain,
                'brand_name': basic_info.get('brand_name'),
                'similarity_score': basic_info.get('similarity_score', 0.5)
            }
            
            return competitor_data
            
        except Exception as e:
            logger.warning(f"Failed to analyze competitor {competitor_domain}: {e}")
            return None
    
    async def _get_basic_competitor_info(self, competitor_url: str) -> Dict[str, Any]:
        try:
            headers = {
                'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36'
            }
            
            response = requests.get(competitor_url, headers=headers, timeout=10)
            response.raise_for_status()
            
            soup = BeautifulSoup(response.content, 'html.parser')
            
            brand_name = self._extract_brand_name(soup)
            similarity_score = self._calculate_similarity_score(soup)
            
            return {
                'brand_name': brand_name,
                'similarity_score': similarity_score
            }
            
        except Exception as e:
            logger.warning(f"Failed to get basic competitor info: {e}")
            return {
                'brand_name': None,
                'similarity_score': 0.5
            }
    
    def _extract_brand_name(self, soup: BeautifulSoup) -> Optional[str]:
        selectors = [
            'h1.logo',
            '.logo h1',
            '.brand-name',
            '.site-title',
            'h1.site-title',
            'title'
        ]
        
        for selector in selectors:
            try:
                element = soup.select_one(selector)
                if element:
                    text = element.get_text().strip()
                    if text and len(text) < 100:
                        return text
            except Exception:
                continue
        
        return None
    
    def _calculate_similarity_score(self, soup: BeautifulSoup) -> float:
        try:
            text_content = soup.get_text().lower()
            
            ecommerce_keywords = [
                'shop', 'store', 'buy', 'cart', 'checkout', 'product',
                'clothing', 'fashion', 'apparel', 'shoes', 'accessories'
            ]
            
            keyword_count = sum(1 for keyword in ecommerce_keywords if keyword in text_content)
            
            score = min(keyword_count / len(ecommerce_keywords), 1.0)
            return round(score, 2)
            
        except Exception:
            return 0.5
    
    def _save_competitor_to_db(self, main_store_domain: str, competitor_data: Dict[str, Any], db: Session):
        try:
            main_store = db.query(Store).filter(Store.domain == main_store_domain).first()
            if not main_store:
                return
            
            competitor = Competitor(
                main_store_id=main_store.id,
                domain=competitor_data['domain'],
                brand_name=competitor_data.get('brand_name'),
                similarity_score=competitor_data.get('similarity_score', 0.5)
            )
            
            db.add(competitor)
            db.flush()
            
            insights = CompetitorInsights(
                competitor_id=competitor.id,
                total_products=0,
                policies_count=0,
                faqs_count=0
            )
            
            db.add(insights)
            
        except Exception as e:
            logger.error(f"Failed to save competitor to database: {e}")
    
    def _extract_domain(self, website_url: str) -> str:
        from urllib.parse import urlparse
        parsed = urlparse(website_url)
        return parsed.netloc.lower()


competitor_service = CompetitorService()
