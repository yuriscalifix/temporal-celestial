"""Quick stats on scraped data."""
import json

with open('data/catalog/all_products.jsonl', encoding='utf-8') as f:
    products = [json.loads(line) for line in f if line.strip()]

total = len(products)
with_sku = sum(1 for p in products if p['sku'])
with_images = sum(1 for p in products if p['images'])
with_brand = sum(1 for p in products if p['brand'])
avg_price = sum(p['price'] for p in products if p['price'] > 0) / sum(1 for p in products if p['price'] > 0)

print(f"📊 **Статистика скрейпінгу**")
print(f"━" * 50)
print(f"Всього товарів: {total}")
print(f"З SKU: {with_sku}/{total} ({with_sku/total*100:.1f}%)")
print(f"З зображеннями: {with_images}/{total} ({with_images/total*100:.1f}%)")
print(f"З брендом: {with_brand}/{total} ({with_brand/total*100:.1f}%)")
print(f"Середня ціна: {avg_price:.2f} грн")
print(f"━" * 50)

# Sample products
print("\n🔍 **Приклади товарів:**")
for p in products[:3]:
    print(f"\n- {p['name']}")
    print(f"  SKU: {p['sku']}")
    print(f"  Ціна: {p['price']} грн")
    print(f"  Бренд: {p['brand']}")
    print(f"  Зображення: {len(p['images'])}")
