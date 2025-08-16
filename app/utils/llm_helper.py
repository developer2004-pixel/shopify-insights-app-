import json
import logging
from typing import Dict, Any, List, Optional
import openai
from app.config import settings

logger = logging.getLogger(__name__)


class LLMHelper:
    def __init__(self):
        if not settings.openai_api_key:
            self.enabled = False
            logger.warning("OpenAI API key not configured - LLM features disabled")
        else:
            openai.api_key = settings.openai_api_key
            self.enabled = True
            logger.info("LLM helper initialized with OpenAI API")
    
    async def structure_product_data(self, raw_products: List[Dict[str, Any]]) -> List[Dict[str, Any]]:
        if not self.enabled:
            logger.warning("LLM not enabled, returning raw product data")
            return raw_products
        
        try:
            prompt = self._create_product_structure_prompt(raw_products)
            response = await self._call_openai(prompt)
            
            if response:
                try:
                    structured_data = json.loads(response)
                    return structured_data
                except json.JSONDecodeError:
                    logger.warning("Failed to parse LLM response as JSON")
                    return raw_products
            
            return raw_products
            
        except Exception as e:
            logger.error(f"Failed to structure product data with LLM: {e}")
            return raw_products
    
    async def extract_faqs_from_text(self, text: str) -> List[Dict[str, str]]:
        if not self.enabled:
            logger.warning("LLM not enabled, returning empty FAQs")
            return []
        
        try:
            prompt = self._create_faq_extraction_prompt(text)
            response = await self._call_openai(prompt)
            
            if response:
                try:
                    faqs = json.loads(response)
                    return faqs
                except json.JSONDecodeError:
                    logger.warning("Failed to parse FAQ response as JSON")
                    return []
            
            return []
            
        except Exception as e:
            logger.error(f"Failed to extract FAQs with LLM: {e}")
            return []
    
    async def clean_and_structure_text(self, text: str, text_type: str) -> str:
        if not self.enabled:
            logger.warning("LLM not enabled, returning cleaned text")
            return self._basic_text_cleanup(text)
        
        try:
            prompt = self._create_text_cleaning_prompt(text, text_type)
            response = await self._call_openai(prompt)
            
            if response:
                return response.strip()
            
            return self._basic_text_cleanup(text)
            
        except Exception as e:
            logger.error(f"Failed to clean text with LLM: {e}")
            return self._basic_text_cleanup(text)
    
    async def categorize_products(self, products: List[Dict[str, Any]]) -> Dict[str, List[str]]:
        if not self.enabled:
            logger.warning("LLM not enabled, returning basic categorization")
            return self._basic_product_categorization(products)
        
        try:
            prompt = self._create_categorization_prompt(products)
            response = await self._call_openai(prompt)
            
            if response:
                try:
                    categories = json.loads(response)
                    return categories
                except json.JSONDecodeError:
                    logger.warning("Failed to parse categorization response as JSON")
                    return self._basic_product_categorization(products)
            
            return self._basic_product_categorization(products)
            
        except Exception as e:
            logger.error(f"Failed to categorize products with LLM: {e}")
            return self._basic_product_categorization(products)
    
    async def _call_openai(self, prompt: str) -> Optional[str]:
        try:
            client = openai.OpenAI(api_key=settings.openai_api_key)
            
            response = client.chat.completions.create(
                model="gpt-3.5-turbo",
                messages=[
                    {"role": "system", "content": "You are a helpful assistant that processes e-commerce data. Provide clean, structured responses in JSON format when requested."},
                    {"role": "user", "content": prompt}
                ],
                max_tokens=2000,
                temperature=0.3
            )
            
            return response.choices[0].message.content
            
        except Exception as e:
            logger.error(f"OpenAI API call failed: {e}")
            return None
    
    def _create_product_structure_prompt(self, products: List[Dict[str, Any]]) -> str:
        return f"""
        Please structure and clean the following product data. Return a JSON array of cleaned products.
        
        Raw products: {json.dumps(products[:3], indent=2)}
        
        For each product, ensure:
        - Title is clean and readable
        - Description is properly formatted (remove HTML if present)
        - Price is in a consistent format
        - All fields are properly filled
        
        Return only the JSON array, no additional text.
        """
    
    def _create_faq_extraction_prompt(self, text: str) -> str:
        return f"""
        Extract FAQs from the following text. Return a JSON array with 'question' and 'answer' fields.
        
        Text: {text[:1000]}
        
        Extract 5-10 relevant questions and answers. Return only the JSON array, no additional text.
        """
    
    def _create_text_cleaning_prompt(self, text: str, text_type: str) -> str:
        return f"""
        Clean and structure the following {text_type} text. Remove HTML tags, normalize spacing, and make it readable.
        
        Text: {text[:500]}
        
        Return only the cleaned text, no additional formatting.
        """
    
    def _create_categorization_prompt(self, products: List[Dict[str, Any]]) -> str:
        return f"""
        Categorize the following products into logical groups. Return a JSON object with category names as keys and arrays of product IDs as values.
        
        Products: {json.dumps(products[:5], indent=2)}
        
        Return only the JSON object, no additional text.
        """
    
    def _basic_text_cleanup(self, text: str) -> str:
        import re
        text = re.sub(r'<[^>]+>', '', text)
        text = re.sub(r'\s+', ' ', text).strip()
        return text
    
    def _basic_product_categorization(self, products: List[Dict[str, Any]]) -> Dict[str, List[str]]:
        categories = {
            'general': [],
            'featured': [],
            'new': []
        }
        
        for i, product in enumerate(products):
            product_id = str(product.get('id', i))
            if i < 3:
                categories['featured'].append(product_id)
            elif i < 6:
                categories['new'].append(product_id)
            else:
                categories['general'].append(product_id)
        
        return categories


llm_helper = LLMHelper()
