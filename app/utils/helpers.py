import re
import logging
from typing import List, Optional, Dict, Any
from urllib.parse import urljoin, urlparse, urlunparse
from fake_useragent import UserAgent
import time

logger = logging.getLogger(__name__)


class URLHelper:
    @staticmethod
    def normalize_url(url: str) -> str:
        parsed = urlparse(url)
        return urlunparse((parsed.scheme, parsed.netloc, parsed.path, '', '', ''))
    
    @staticmethod
    def is_shopify_store(url: str) -> bool:
        try:
            parsed = urlparse(url)
            domain = parsed.netloc.lower()
            
            shopify_indicators = [
                '.myshopify.com',
                'shopify',
                'shop'
            ]
            
            return any(indicator in domain for indicator in shopify_indicators)
        except Exception:
            return False
    
    @staticmethod
    def get_domain(url: str) -> str:
        try:
            if hasattr(url, 'netloc'):
                return url.netloc.lower()
            else:
                parsed = urlparse(str(url))
                return parsed.netloc.lower()
        except Exception:
            return str(url).lower()
    
    @staticmethod
    def build_url(base_url: str, path: str) -> str:
        try:
            return urljoin(base_url, path)
        except Exception:
            return path


class TextHelper:
    @staticmethod
    def clean_text(text: str) -> str:
        if not text:
            return ""
        
        text = re.sub(r'\s+', ' ', text.strip())
        text = re.sub(r'<[^>]+>', '', text)
        text = re.sub(r'[^\w\s\.\,\!\?\-\:\;\(\)]', '', text)
        
        return text.strip()
    
    @staticmethod
    def extract_emails(text: str) -> List[str]:
        email_pattern = r'\b[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Z|a-z]{2,}\b'
        emails = re.findall(email_pattern, text)
        return list(set(emails))
    
    @staticmethod
    def extract_phone_numbers(text: str) -> List[str]:
        patterns = [
            r'\+?[\d\s\-\(\)]{10,}',
            r'[\d\s\-\(\)]{10,}',
            r'\+?[\d\s\-]{10,}',
        ]
        
        phone_numbers = []
        for pattern in patterns:
            matches = re.findall(pattern, text)
            phone_numbers.extend(matches)
        
        cleaned_numbers = []
        for number in phone_numbers:
            cleaned = re.sub(r'[^\d\+]', '', number)
            if len(cleaned) >= 10:
                cleaned_numbers.append(cleaned)
        
        return list(set(cleaned_numbers))
    
    @staticmethod
    def extract_social_handles(text: str) -> Dict[str, str]:
        social_patterns = {
            'instagram': r'@?([a-zA-Z0-9._]{1,30})',
            'facebook': r'(?:facebook\.com/|fb\.com/)([a-zA-Z0-9._]{1,50})',
            'twitter': r'(?:twitter\.com/|x\.com/)([a-zA-Z0-9._]{1,15})',
            'tiktok': r'(?:tiktok\.com/@)([a-zA-Z0-9._]{1,24})',
            'youtube': r'(?:youtube\.com/(?:c/|channel/|user/))([a-zA-Z0-9._-]{1,50})',
            'linkedin': r'(?:linkedin\.com/(?:company/|in/))([a-zA-Z0-9._-]{1,50})',
            'pinterest': r'(?:pinterest\.com/)([a-zA-Z0-9._-]{1,30})'
        }
        
        social_handles = {}
        for platform, pattern in social_patterns.items():
            matches = re.findall(pattern, text, re.IGNORECASE)
            if matches:
                social_handles[platform] = matches[0]
        
        return social_handles


class ScrapingHelper:
    def __init__(self):
        self.user_agent = UserAgent()
        self.last_request_time = 0
    
    def get_random_user_agent(self) -> str:
        try:
            return self.user_agent.random
        except Exception:
            return "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36"
    
    def respect_rate_limit(self, delay: float = 2.0):
        current_time = time.time()
        time_since_last = current_time - self.last_request_time
        
        if time_since_last < delay:
            sleep_time = delay - time_since_last
            time.sleep(sleep_time)
        
        self.last_request_time = time.time()
    
    def is_valid_url(self, url: str) -> bool:
        try:
            parsed = urlparse(url)
            return all([parsed.scheme, parsed.netloc])
        except Exception:
            return False


class DataHelper:
    @staticmethod
    def merge_dicts(dict1: Dict[str, Any], dict2: Dict[str, Any]) -> Dict[str, Any]:
        result = dict1.copy()
        result.update(dict2)
        return result
    
    @staticmethod
    def remove_none_values(data: Dict[str, Any]) -> Dict[str, Any]:
        return {k: v for k, v in data.items() if v is not None}
    
    @staticmethod
    def flatten_list(nested_list: List[Any]) -> List[Any]:
        flattened = []
        for item in nested_list:
            if isinstance(item, list):
                flattened.extend(DataHelper.flatten_list(item))
            else:
                flattened.append(item)
        return flattened
    
    @staticmethod
    def chunk_list(lst: List[Any], chunk_size: int) -> List[List[Any]]:
        return [lst[i:i + chunk_size] for i in range(0, len(lst), chunk_size)]


class ValidationHelper:
    @staticmethod
    def validate_url(url: str) -> bool:
        try:
            result = urlparse(url)
            return all([result.scheme, result.netloc])
        except Exception:
            return False
    
    @staticmethod
    def validate_email(email: str) -> bool:
        pattern = r'^[a-zA-Z0-9._%+-]+@[a-zA-Z0-9.-]+\.[a-zA-Z]{2,}$'
        return bool(re.match(pattern, email))
    
    @staticmethod
    def validate_phone(phone: str) -> bool:
        cleaned = re.sub(r'[^\d\+]', '', phone)
        return len(cleaned) >= 10 and len(cleaned) <= 15
