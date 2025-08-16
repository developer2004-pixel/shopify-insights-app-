import asyncio
import logging
import json
import time
from typing import List, Dict, Any, Optional, Tuple
from urllib.parse import urljoin, urlparse
import requests
from bs4 import BeautifulSoup
from selenium import webdriver
from selenium.webdriver.chrome.options import Options
from selenium.webdriver.common.by import By
from selenium.webdriver.support.ui import WebDriverWait
from selenium.webdriver.support import expected_conditions as EC
from selenium.common.exceptions import TimeoutException, WebDriverException
from webdriver_manager.chrome import ChromeDriverManager
import re

from app.config import settings
from app.utils.helpers import URLHelper, TextHelper, ScrapingHelper, ValidationHelper
from app.utils.llm_helper import llm_helper

logger = logging.getLogger(__name__)


class ShopifyScraperService:
    def __init__(self):
        self.session = requests.Session()
        self.scraping_helper = ScrapingHelper()
        self.driver = None
        self._setup_session()
    
    def _setup_session(self):
        self.session.headers.update({
            'User-Agent': self.scraping_helper.get_random_user_agent(),
            'Accept': 'text/html,application/xhtml+xml,application/xml;q=0.9,image/webp,*/*;q=0.8',
            'Accept-Language': 'en-US,en;q=0.5',
            'Accept-Encoding': 'gzip, deflate',
            'Connection': 'keep-alive',
            'Upgrade-Insecure-Requests': '1',
        })
    
    async def scrape_store_insights(self, website_url: str) -> Dict[str, Any]:
        try:
            logger.info(f"Starting to scrape store: {website_url}")
            
            if hasattr(website_url, 'url'):
                website_url = website_url.url
            elif hasattr(website_url, '__str__'):
                website_url = str(website_url)
            
            if not ValidationHelper.validate_url(website_url):
                raise ValueError("Invalid website URL")
            
            base_url = URLHelper.normalize_url(website_url)
            domain = URLHelper.get_domain(base_url)
            
            insights = {
                'store_info': {'domain': domain},
                'products': {'total_count': 0, 'hero_products': [], 'catalog': []},
                'policies': {},
                'faqs': [],
                'social_media': {},
                'contact': {'emails': [], 'phone_numbers': []},
                'brand_context': '',
                'important_links': {}
            }
            
            logger.info("Scraping products...")
            products_data = await self._scrape_products(base_url)
            insights['products'].update(products_data)
            
            logger.info("Scraping homepage...")
            homepage_data = await self._scrape_homepage(base_url)
            
            if 'store_info' in homepage_data:
                insights['store_info'].update(homepage_data['store_info'])
            
            if 'brand_context' in homepage_data:
                insights['brand_context'] = homepage_data['brand_context']
            
            logger.info("Scraping policies...")
            policies = await self._scrape_policies(base_url)
            insights['policies'].update(policies)
            
            logger.info("Scraping FAQs...")
            faqs = await self._scrape_faqs(base_url)
            insights['faqs'] = faqs
            
            logger.info("Scraping contact information...")
            contact_info = await self._scrape_contact_info(base_url)
            insights['contact'].update(contact_info)
            
            logger.info("Scraping social media...")
            social_media = await self._scrape_social_media(base_url)
            insights['social_media'].update(social_media)
            
            logger.info("Scraping important links...")
            important_links = await self._scrape_important_links(base_url)
            insights['important_links'].update(important_links)
            
            if insights['products']['catalog']:
                logger.info("Structuring product data with LLM...")
                structured_products = await llm_helper.structure_product_data(
                    insights['products']['catalog']
                )
                insights['products']['catalog'] = structured_products
            
            if insights['brand_context']:
                insights['brand_context'] = await llm_helper.clean_and_structure_text(
                    insights['brand_context'], 'brand description'
                )
            
            logger.info(f"Successfully scraped store: {domain}")
            return insights
            
        except Exception as e:
            logger.error(f"Failed to scrape store {website_url}: {e}")
            raise
    
    async def _scrape_products(self, base_url: str) -> Dict[str, Any]:
        try:
            products_json_url = urljoin(base_url, '/products.json')
            
            try:
                response = self.session.get(
                    products_json_url,
                    timeout=settings.request_timeout
                )
                response.raise_for_status()
                
                products_data = response.json()
                products = products_data.get('products', [])
                
                if products:
                    logger.info(f"Found {len(products)} products via JSON endpoint")
                    return self._process_products_json(products, base_url)
                
            except Exception as e:
                logger.warning(f"Failed to get products from JSON endpoint: {e}")
            
            logger.info("Falling back to manual product scraping...")
            return await self._scrape_products_manually(base_url)
            
        except Exception as e:
            logger.error(f"Failed to scrape products: {e}")
            return {'total_count': 0, 'hero_products': [], 'catalog': []}
    
    def _process_products_json(self, products: List[Dict], base_url: str) -> Dict[str, Any]:
        processed_products = []
        
        for product in products:
            processed_product = {
                'id': str(product.get('id', '')),
                'title': product.get('title', ''),
                'description': product.get('body_html', ''),
                'price': product.get('variants', [{}])[0].get('price', '') if product.get('variants') else '',
                'currency': 'USD',
                'image_url': product.get('images', [{}])[0].get('src', '') if product.get('images') else '',
                'product_url': urljoin(base_url, f"/products/{product.get('handle', '')}"),
                'available': product.get('available', False),
                'tags': product.get('tags', []),
                'category': product.get('product_type', ''),
                'vendor': product.get('vendor', ''),
                'product_type': product.get('product_type', ''),
                'variants': product.get('variants', [])
            }
            processed_products.append(processed_product)
        
        return {
            'total_count': len(processed_products),
            'hero_products': processed_products[:5],
            'catalog': processed_products
        }
    
    async def _scrape_products_manually(self, base_url: str) -> Dict[str, Any]:
        try:
            logger.warning("Manual product scraping not implemented - JSON endpoint should work for most stores")
            return {'total_count': 0, 'hero_products': [], 'catalog': []}
            
        except Exception as e:
            logger.error(f"Manual product scraping failed: {e}")
            return {'total_count': 0, 'hero_products': [], 'catalog': []}
    
    async def _scrape_homepage(self, base_url: str) -> Dict[str, Any]:
        try:
            response = self.session.get(base_url, timeout=settings.request_timeout)
            response.raise_for_status()
            
            soup = BeautifulSoup(response.content, 'html.parser')
            
            brand_name = self._extract_brand_name(soup)
            brand_context = self._extract_brand_context(soup)
            logo_url = self._extract_logo_url(soup, base_url)
            
            return {
                'store_info': {
                    'brand_name': brand_name,
                    'logo_url': logo_url,
                    'description': brand_context
                },
                'brand_context': brand_context
            }
            
        except Exception as e:
            logger.error(f"Failed to scrape homepage: {e}")
            return {}
    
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
                        return TextHelper.clean_text(text)
            except Exception:
                continue
        
        return None
    
    def _extract_brand_context(self, soup: BeautifulSoup) -> str:
        selectors = [
            '.about-section',
            '.brand-description',
            '.hero-description',
            '.main-content p',
            '.content p'
        ]
        
        for selector in selectors:
            try:
                elements = soup.select(selector)
                if elements:
                    text = ' '.join([elem.get_text().strip() for elem in elements[:3]])
                    if text:
                        return TextHelper.clean_text(text[:500])
            except Exception:
                continue
        
        return ""
    
    def _extract_logo_url(self, soup: BeautifulSoup, base_url: str) -> Optional[str]:
        try:
            logo_selectors = [
                '.logo img',
                '.brand-logo img',
                '.site-logo img',
                'img[alt*="logo"]',
                'img[alt*="brand"]'
            ]
            
            for selector in logo_selectors:
                img = soup.select_one(selector)
                if img and img.get('src'):
                    src = img['src']
                    if src.startswith('//'):
                        src = 'https:' + src
                    elif src.startswith('/'):
                        src = urljoin(base_url, src)
                    return src
            
        except Exception as e:
            logger.warning(f"Failed to extract logo: {e}")
        
        return None
    
    async def _scrape_policies(self, base_url: str) -> Dict[str, str]:
        policies = {}
        
        policy_paths = {
            'privacy_policy': ['/privacy-policy', '/privacy', '/privacy-policy.html'],
            'return_policy': ['/return-policy', '/returns', '/return-policy.html'],
            'refund_policy': ['/refund-policy', '/refunds', '/refund-policy.html'],
            'shipping_policy': ['/shipping-policy', '/shipping', '/shipping-policy.html'],
            'terms_of_service': ['/terms', '/terms-of-service', '/terms.html']
        }
        
        for policy_type, paths in policy_paths.items():
            for path in paths:
                try:
                    policy_url = urljoin(base_url, path)
                    response = self.session.get(policy_url, timeout=settings.request_timeout)
                    
                    if response.status_code == 200:
                        soup = BeautifulSoup(response.content, 'html.parser')
                        content = soup.get_text()
                        
                        if content and len(content) > 100:
                            policies[policy_type] = TextHelper.clean_text(content[:1000])
                            break
                            
                except Exception as e:
                    logger.debug(f"Failed to scrape {policy_type} from {path}: {e}")
                    continue
        
        return policies
    
    async def _scrape_faqs(self, base_url: str) -> List[Dict[str, str]]:
        faqs = []
        
        faq_paths = [
            '/faq',
            '/faqs',
            '/help',
            '/support',
            '/customer-service',
            '/frequently-asked-questions'
        ]
        
        for path in faq_paths:
            try:
                faq_url = urljoin(base_url, path)
                response = self.session.get(faq_url, timeout=settings.request_timeout)
                
                if response.status_code == 200:
                    soup = BeautifulSoup(response.content, 'html.parser')
                    content = soup.get_text()
                    
                    if content and len(content) > 200:
                        extracted_faqs = await llm_helper.extract_faqs_from_text(content)
                        if extracted_faqs:
                            faqs.extend(extracted_faqs)
                            break
                            
            except Exception as e:
                logger.debug(f"Failed to scrape FAQs from {path}: {e}")
                continue
        
        return faqs
    
    async def _scrape_contact_info(self, base_url: str) -> Dict[str, Any]:
        contact_info = {
            'emails': [],
            'phone_numbers': [],
            'addresses': []
        }
        
        contact_paths = [
            '/contact',
            '/contact-us',
            '/about',
            '/about-us',
            '/customer-service'
        ]
        
        for path in contact_paths:
            try:
                contact_url = urljoin(base_url, path)
                response = self.session.get(contact_url, timeout=settings.request_timeout)
                
                if response.status_code == 200:
                    soup = BeautifulSoup(response.content, 'html.parser')
                    content = soup.get_text()
                    
                    emails = TextHelper.extract_emails(content)
                    contact_info['emails'].extend(emails)
                    
                    phone_numbers = TextHelper.extract_phone_numbers(content)
                    contact_info['phone_numbers'].extend(phone_numbers)
                    
                    address_pattern = r'\d+\s+[A-Za-z\s]+(?:Street|St|Avenue|Ave|Road|Rd|Lane|Ln|Drive|Dr)'
                    addresses = re.findall(address_pattern, content, re.IGNORECASE)
                    contact_info['addresses'].extend(addresses)
                    
            except Exception as e:
                logger.debug(f"Failed to scrape contact info from {path}: {e}")
                continue
        
        contact_info['emails'] = list(set(contact_info['emails']))
        contact_info['phone_numbers'] = list(set(contact_info['phone_numbers']))
        contact_info['addresses'] = list(set(contact_info['addresses']))
        
        return contact_info
    
    async def _scrape_social_media(self, base_url: str) -> Dict[str, str]:
        try:
            response = self.session.get(base_url, timeout=settings.request_timeout)
            response.raise_for_status()
            
            soup = BeautifulSoup(response.content, 'html.parser')
            content = soup.get_text()
            
            social_handles = TextHelper.extract_social_handles(content)
            
            social_links = soup.find_all('a', href=True)
            for link in social_links:
                href = link['href'].lower()
                if 'instagram.com' in href:
                    social_handles['instagram'] = href.split('/')[-1]
                elif 'facebook.com' in href:
                    social_handles['facebook'] = href.split('/')[-1]
                elif 'twitter.com' in href or 'x.com' in href:
                    social_handles['twitter'] = href.split('/')[-1]
                elif 'tiktok.com' in href:
                    social_handles['tiktok'] = href.split('/')[-1]
            
            return social_handles
            
        except Exception as e:
            logger.error(f"Failed to scrape social media: {e}")
            return {}
    
    async def _scrape_important_links(self, base_url: str) -> Dict[str, str]:
        important_links = {}
        
        link_paths = {
            'order_tracking': ['/track-order', '/order-tracking', '/track'],
            'contact_us': ['/contact', '/contact-us'],
            'blog': ['/blog', '/news', '/articles'],
            'about_us': ['/about', '/about-us'],
            'help_center': ['/help', '/support', '/faq'],
            'size_guide': ['/size-guide', '/sizing', '/size-chart'],
            'shipping_info': ['/shipping', '/shipping-info', '/delivery']
        }
        
        for link_type, paths in link_paths.items():
            for path in paths:
                try:
                    link_url = urljoin(base_url, path)
                    response = self.session.head(link_url, timeout=10)
                    
                    if response.status_code == 200:
                        important_links[link_type] = link_url
                        break
                        
                except Exception:
                    continue
        
        return important_links
    
    def cleanup(self):
        if self.driver:
            try:
                self.driver.quit()
            except Exception:
                pass
            self.driver = None
        
        if self.session:
            self.session.close()


scraper_service = ShopifyScraperService()
