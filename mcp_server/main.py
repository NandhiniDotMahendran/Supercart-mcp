from mcp.server.fastmcp import FastMCP
from sentence_transformers import SentenceTransformer
from chromadb.utils import embedding_functions
import chromadb
import mysql.connector
import json, os
import numpy as np
from dotenv import load_dotenv
load_dotenv()

PORT = int(os.getenv("PORT", 8000))
mcp = FastMCP("smartcart", host="0.0.0.0", port=PORT)
# ── MySQL ───────────────────────────────────────────────────
def get_db():
    return mysql.connector.connect(
        host=os.getenv("MYSQL_HOST"),
        user=os.getenv("MYSQL_USER"),
        password=os.getenv("MYSQL_PASSWORD"),
        database=os.getenv("MYSQL_DATABASE"),
        port=int(os.getenv("MYSQL_PORT", 3306))
    )

def fetch_all_products():
    conn = get_db()
    cursor = conn.cursor(dictionary=True)
    cursor.execute("SELECT * FROM products")
    products = cursor.fetchall()
    cursor.close()
    conn.close()
    return products

# ── ChromaDB Setup ──────────────────────────────────────────
BASE_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
CHROMA_PATH = os.path.join(BASE_DIR, "chroma_db")

chroma_client = chromadb.PersistentClient(path=CHROMA_PATH)
embedding_fn = embedding_functions.SentenceTransformerEmbeddingFunction(
    model_name="all-MiniLM-L6-v2"
)
collection = chroma_client.get_or_create_collection(
    name="products",
    embedding_function=embedding_fn
)

# ── Index products only if ChromaDB is empty ────────────────
def index_products_if_needed():
    if collection.count() == 0:
        print("⚙️  First time — indexing products into ChromaDB...")
        products = fetch_all_products()

        ids, documents, metadatas = [], [], []
        for p in products:
            ids.append(str(p["id"]))
            documents.append(
                f"{p['name']} {p['category']} {p['subcategory']} "
                f"{p['brand']} {p['description']}"
            )
            metadatas.append({
                "name": p["name"],
                "price": float(p["price"]),
                "category": p["category"],
                "subcategory": str(p["subcategory"]),
                "rating": float(p["rating"]),
                "stock": int(p["stock"]),
                "product_id": str(p["id"])
            })

        # Insert in batches of 100
        batch = 100
        for i in range(0, len(ids), batch):
            collection.add(
                ids=ids[i:i+batch],
                documents=documents[i:i+batch],
                metadatas=metadatas[i:i+batch]
            )
            print(f"  Indexed {min(i+batch, len(ids))}/{len(ids)}...")

        print(f"✅ {len(ids)} products indexed in ChromaDB!")
    else:
        print(f"✅ ChromaDB ready — {collection.count()} products loaded instantly!")

index_products_if_needed()

ORDERS = {
    "ORD-001": {"status": "Out for Delivery", "item": "iPhone 15 Pro", "eta": "Today 6 PM"},
    "ORD-002": {"status": "Processing", "item": "Nike Air Max 270", "eta": "2-3 days"},
    "ORD-003": {"status": "Delivered", "item": "PS5 DualSense Controller", "eta": "Delivered yesterday"},
}

# ── Tools ───────────────────────────────────────────────────
@mcp.tool()
def search_products(query: str) -> str:
    """Search products using natural language — understands meaning not just keywords"""
    results = collection.query(query_texts=[query], n_results=5)
    products = [
        {
            "name": m["name"],
            "price_aed": m["price"],
            "category": m["category"],
            "rating": m["rating"],
            "in_stock": m["stock"] > 0
        }
        for m in results["metadatas"][0]
    ]
    return json.dumps(products)

@mcp.tool()
def filter_by_price(min_price: int, max_price: int) -> str:
    """Filter products within a price range in AED"""
    conn = get_db()
    cursor = conn.cursor(dictionary=True)
    cursor.execute("""
        SELECT name, price, category, rating
        FROM products
        WHERE price BETWEEN %s AND %s
        ORDER BY rating DESC LIMIT 5
    """, (min_price, max_price))
    results = cursor.fetchall()
    cursor.close()
    conn.close()
    return json.dumps([{"name": r["name"], "price_aed": float(r["price"]), "category": r["category"], "rating": float(r["rating"])} for r in results])

@mcp.tool()
def get_product_detail(product_id: str) -> str:
    """Get full details of a product by ID like E001 or G001"""
    conn = get_db()
    cursor = conn.cursor(dictionary=True)
    cursor.execute("SELECT * FROM products WHERE id = %s", (product_id,))
    product = cursor.fetchone()
    cursor.close()
    conn.close()
    if not product:
        return json.dumps({"error": "Product not found"})
    return json.dumps({k: float(v) if isinstance(v, __import__('decimal').Decimal) else v for k, v in product.items()})

@mcp.tool()
def get_recommendations(category: str) -> str:
    """Get top rated products in a category like Electronics, Gaming, Fashion, Home, Beauty, Sports, Kids"""
    # Why: Combine semantic + category filter in one ChromaDB call
    results = collection.query(
        query_texts=[category],
        n_results=5,
        where={"category": category}
    )
    if not results["metadatas"][0]:
        # Fallback to MySQL if ChromaDB filter returns nothing
        conn = get_db()
        cursor = conn.cursor(dictionary=True)
        cursor.execute("""
            SELECT name, price, rating, subcategory
            FROM products WHERE category LIKE %s
            ORDER BY rating DESC LIMIT 5
        """, (f"%{category}%",))
        rows = cursor.fetchall()
        cursor.close()
        conn.close()
        return json.dumps([{"name": r["name"], "price_aed": float(r["price"]), "rating": float(r["rating"])} for r in rows])

    return json.dumps([
        {"name": m["name"], "price_aed": m["price"], "rating": m["rating"], "subcategory": m["subcategory"]}
        for m in results["metadatas"][0]
    ])

@mcp.tool()
def get_order_status(order_id: str) -> str:
    """Track an order by order ID like ORD-001"""
    order = ORDERS.get(order_id.upper())
    if not order:
        return json.dumps({"error": "Order not found"})
    return json.dumps({"status": order["status"], "eta": order["eta"]})

@mcp.tool()
def get_deals() -> str:
    """Get current top deals with 15% discount"""
    conn = get_db()
    cursor = conn.cursor(dictionary=True)
    cursor.execute("SELECT name, price FROM products ORDER BY rating DESC LIMIT 5")
    results = cursor.fetchall()
    cursor.close()
    conn.close()
    return json.dumps([{"name": r["name"], "original_aed": float(r["price"]), "deal_aed": round(float(r["price"]) * 0.85, 0)} for r in results])

@mcp.tool()
def check_delivery(area: str) -> str:
    """Check delivery availability and time for Dubai areas"""
    zones = {
        "downtown": {"available": True, "eta": "Same day by 9 PM", "fee_aed": 0},
        "marina": {"available": True, "eta": "Same day by 9 PM", "fee_aed": 0},
        "jvc": {"available": True, "eta": "Next day by 2 PM", "fee_aed": 10},
        "deira": {"available": True, "eta": "Same day by 9 PM", "fee_aed": 0},
        "sharjah": {"available": True, "eta": "Next day by 6 PM", "fee_aed": 15},
        "abu dhabi": {"available": True, "eta": "2-3 days", "fee_aed": 20},
    }
    result = zones.get(area.lower().strip(), {"available": True, "eta": "2-3 business days", "fee_aed": 15})
    return json.dumps({"area": area, **result})

if __name__ == "__main__":
    mcp.run(transport="sse")