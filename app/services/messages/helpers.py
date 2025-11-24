import re
from typing import List, Dict, Any, Optional

# Re-using the logic from previous implementation but adapting to new structure

def normalize_text(text: str) -> str:
    if not text: return ""
    return re.sub(r'\s+', ' ', text.lower().strip())

class PineconeAssistant:
    def chat(self, messages: List[Dict[str, str]], filter: Optional[Dict] = None) -> Dict[str, Any]:
        last_msg = messages[-1]['content'].lower()
        citations = []
        if "haval h6" in last_msg and "решітка" in last_msg:
            citations.append({
                "metadata": {
                    "product_name": "Решітка бампера нижня",
                    "sku": "H6-LOW-GRILL",
                    "actual_price": 13175,
                    "url": "https://knr.net.ua/haval/h6-ii/grill",
                    "stock_available": True,
                    "stock_updated_at": "2025-11-09",
                    "price": 13175
                },
                "text": "Решітка бампера нижня для Haval H6 II. Ціна 13175 грн."
            })
        elif "oil" in last_msg or "масло" in last_msg:
             citations.append({
                "metadata": {
                    "product_name": "Масло 5W-30 синтетичне",
                    "sku": "GW-OIL-5W30",
                    "current_price": 850,
                    "url": "https://knr.net.ua/great-wall/oil",
                    "stock_available": True,
                    "stock_updated_at": "2025-11-20"
                },
                "text": "Масло 5W-30."
            })
        elif "6q0-615-301" in last_msg:
             citations.append({
                "metadata": {
                    "sku": "6Q0-615-301",
                    "product_name": "Диск гальмівний передній",
                    "actual_price": 2657,
                    "url": "https://knr.net.ua/jac/1045/brake-disc-front",
                    "stock_available": True,
                    "stock_updated_at": "2025-11-20"
                },
                "text": "Диск гальмівний."
            })
        return {"citations": citations}

# Regex
YEAR_REGEX = r'\b(19|20)\d{2}\b'
PHONE_REGEX = r'(?:\+?38)?0\d{9}'
PRICE_REGEX = r'(\d[\d\s.,]*)\s*(грн|uah|UAH)?'
URL_REGEX = r'(https://(?:[\w-]+\.)?knr\.net\.ua[^\s]*)'
ID_REGEX_NUM = r'\b(\d{4,})\b'
ID_REGEX_OEM = r'(?:sku|код|артикул|oem|id|pn|p\/n)?[:\s#-]*([A-ZА-Я0-9-]{5,})'

def extract_year(text: str) -> Optional[int]:
    match = re.search(YEAR_REGEX, text)
    return int(match.group(0)) if match else None

def extract_phone(text: str) -> Optional[str]:
    clean = re.sub(r'[^\d+]', '', text)
    match = re.search(r'(\+?38)?(0\d{9})$', clean)
    return f"+38{match.group(2)}" if match else None

def extract_price(text: str) -> Optional[float]:
    match = re.search(PRICE_REGEX, text, re.IGNORECASE)
    if match:
        try:
            val = float(match.group(1).replace(' ', '').replace(',', '.'))
            if 2 < val < 100000: return val
        except: pass
    return None

def extract_url(text: str) -> Optional[str]:
    match = re.search(URL_REGEX, text, re.IGNORECASE)
    return match.group(1) if match else None

def detect_id_search(text: str) -> Optional[str]:
    m1 = re.search(ID_REGEX_NUM, text)
    if m1: return m1.group(1)
    m2 = re.search(ID_REGEX_OEM, text, re.IGNORECASE)
    if m2: return m2.group(1)
    return None
