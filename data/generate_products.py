from dotenv import load_dotenv
load_dotenv()

import os
import random
import mysql.connector

conn = mysql.connector.connect(
    host=os.getenv("MYSQL_HOST"),
    user=os.getenv("MYSQL_USER"),
    password=os.getenv("MYSQL_PASSWORD"),
    database=os.getenv("MYSQL_DATABASE")
)
cursor = conn.cursor()

# Industry-realistic product templates
catalog = {
    "Electronics": {
        "Smartphones": [
            ("iPhone 15", "Apple", 3999), ("iPhone 14", "Apple", 2999),
            ("Samsung Galaxy A54", "Samsung", 1499), ("Samsung Galaxy A34", "Samsung", 1199),
            ("Xiaomi 13 Pro", "Xiaomi", 2499), ("Xiaomi Redmi Note 12", "Xiaomi", 799),
            ("OnePlus 11", "OnePlus", 2299), ("Google Pixel 7", "Google", 2799),
            ("Oppo Reno 8", "Oppo", 1299), ("Vivo V27", "Vivo", 1099),
        ],
        "Laptops": [
            ("MacBook Air M2", "Apple", 5499), ("HP Pavilion 15", "HP", 2499),
            ("Lenovo IdeaPad 5", "Lenovo", 2199), ("Asus VivoBook 15", "Asus", 1999),
            ("Acer Aspire 5", "Acer", 1799), ("Dell Inspiron 15", "Dell", 2299),
            ("MSI Modern 14", "MSI", 2699), ("Huawei MateBook D15", "Huawei", 1899),
        ],
        "Tablets": [
            ("Samsung Galaxy Tab S8", "Samsung", 2299), ("iPad Air", "Apple", 2799),
            ("Lenovo Tab P12", "Lenovo", 1299), ("Xiaomi Pad 6", "Xiaomi", 999),
            ("Huawei MatePad 11", "Huawei", 1499),
        ],
        "Audio": [
            ("Bose QuietComfort 45", "Bose", 1099), ("JBL Flip 6", "JBL", 449),
            ("Marshall Emberton II", "Marshall", 599), ("Jabra Evolve2 75", "Jabra", 1899),
            ("Sennheiser HD 450BT", "Sennheiser", 699),
        ],
    },
    "Gaming": {
        "Games": [
            ("FIFA 24", "EA Sports", 249), ("Call of Duty MW3", "Activision", 299),
            ("Spider-Man 2", "Sony", 299), ("Hogwarts Legacy", "WB Games", 199),
            ("Elden Ring", "Bandai Namco", 199), ("God of War Ragnarok", "Sony", 249),
            ("The Last of Us Part I", "Sony", 199), ("Forza Horizon 5", "Microsoft", 199),
        ],
        "Accessories": [
            ("Xbox Wireless Controller", "Microsoft", 249), ("PS5 Pulse 3D Headset", "Sony", 399),
            ("Razer Kraken Headset", "Razer", 299), ("SteelSeries Arctis 7", "SteelSeries", 499),
            ("HyperX Cloud II", "HyperX", 349), ("Corsair K70 Keyboard", "Corsair", 649),
        ],
    },
    "Fashion": {
        "Mens Shoes": [
            ("Puma RS-X", "Puma", 449), ("New Balance 574", "New Balance", 499),
            ("Converse Chuck Taylor", "Converse", 299), ("Vans Old Skool", "Vans", 349),
            ("Reebok Classic", "Reebok", 399), ("Skechers Go Walk", "Skechers", 299),
        ],
        "Womens Shoes": [
            ("Steve Madden Heels", "Steve Madden", 499), ("Aldo Sandals", "Aldo", 349),
            ("Nine West Pumps", "Nine West", 449), ("Clarks Desert Boot", "Clarks", 599),
        ],
        "Mens Clothing": [
            ("H&M Slim Fit Shirt", "H&M", 89), ("Zara Chino Pants", "Zara", 199),
            ("Gap Hoodie", "Gap", 249), ("Ralph Lauren Oxford Shirt", "Ralph Lauren", 349),
            ("Calvin Klein T-Shirt", "Calvin Klein", 149),
        ],
        "Womens Clothing": [
            ("H&M Floral Blouse", "H&M", 99), ("Zara Wide Leg Pants", "Zara", 219),
            ("Mango Blazer", "Mango", 399), ("Forever 21 Mini Dress", "Forever 21", 129),
            ("Marks Spencer Cardigan", "M&S", 199),
        ],
        "Accessories": [
            ("Fossil Gen 6 Watch", "Fossil", 899), ("Guess Handbag", "Guess", 699),
            ("Swarovski Necklace", "Swarovski", 549), ("Coach Wallet", "Coach", 499),
        ],
    },
    "Home": {
        "Kitchen": [
            ("Tefal Air Fryer", "Tefal", 449), ("Black Decker Toaster", "Black+Decker", 199),
            ("Braun Hand Blender", "Braun", 299), ("KitchenAid Stand Mixer", "KitchenAid", 1999),
            ("Cuisinart Food Processor", "Cuisinart", 699), ("Ninja Blender", "Ninja", 499),
            ("De Longhi Espresso", "De Longhi", 1299), ("Moulinex Juicer", "Moulinex", 249),
        ],
        "Cleaning": [
            ("Miele C3 Vacuum", "Miele", 1499), ("Karcher Steam Cleaner", "Karcher", 899),
            ("Black Decker Dustbuster", "Black+Decker", 299), ("Shark Navigator", "Shark", 799),
        ],
        "Furniture": [
            ("IKEA KALLAX Shelf", "IKEA", 399), ("IKEA MALM Bed Frame", "IKEA", 899),
            ("IKEA LACK Side Table", "IKEA", 99), ("IKEA BILLY Bookcase", "IKEA", 299),
        ],
    },
    "Beauty": {
        "Skincare": [
            ("Cetaphil Moisturizer", "Cetaphil", 89), ("Neutrogena Hydro Boost", "Neutrogena", 129),
            ("The Ordinary Niacinamide", "The Ordinary", 49), ("CeraVe Foaming Cleanser", "CeraVe", 79),
            ("Olay Regenerist Serum", "Olay", 149), ("Estee Lauder Advanced Night Repair", "Estee Lauder", 599),
        ],
        "Makeup": [
            ("MAC Studio Fix Powder", "MAC", 149), ("NYX Setting Spray", "NYX", 79),
            ("Maybelline Fit Me Foundation", "Maybelline", 69), ("L'Oreal Mascara", "LOreal", 59),
            ("Fenty Beauty Foundation", "Fenty", 199), ("NARS Blush", "NARS", 179),
        ],
        "Hair Care": [
            ("Pantene Pro-V Shampoo", "Pantene", 39), ("TRESemme Conditioner", "TRESemme", 45),
            ("Moroccan Oil Treatment", "Moroccanoil", 199), ("Kerastase Shampoo", "Kerastase", 299),
            ("GHD Platinum Straightener", "GHD", 1499),
        ],
    },
    "Sports": {
        "Fitness Equipment": [
            ("Bowflex Dumbbells", "Bowflex", 1499), ("TRX Suspension Trainer", "TRX", 599),
            ("Resistance Bands Set", "Fit Simplify", 99), ("Yoga Mat Premium", "Lululemon", 299),
            ("Jump Rope Speed", "CrossRope", 199), ("Pull Up Bar", "Iron Gym", 149),
        ],
        "Outdoor": [
            ("Coleman Camping Tent", "Coleman", 599), ("Osprey Backpack 50L", "Osprey", 899),
            ("Salomon Trail Shoes", "Salomon", 699), ("The North Face Jacket", "The North Face", 999),
        ],
        "Nutrition": [
            ("Whey Protein 2kg", "Optimum Nutrition", 299), ("Creatine Monohydrate", "MyProtein", 99),
            ("BCAA Powder", "MuscleTech", 149), ("Pre Workout C4", "Cellucor", 179),
        ],
    },
    "Kids": {
        "Toys": [
            ("Nerf Elite Blaster", "Nerf", 149), ("Play-Doh Mega Set", "Play-Doh", 129),
            ("Monopoly Board Game", "Hasbro", 99), ("UNO Card Game", "Mattel", 39),
            ("Jenga Classic", "Hasbro", 59), ("Rubiks Cube", "Rubiks", 49),
        ],
        "Education": [
            ("Osmo Learning Kit", "Osmo", 499), ("LeapFrog Reading System", "LeapFrog", 299),
            ("National Geographic Kids Science Kit", "National Geographic", 149),
            ("Melissa Doug Wooden Puzzles", "Melissa Doug", 89),
        ],
        "Baby": [
            ("Pampers Premium Diapers", "Pampers", 89), ("Johnson Baby Lotion", "Johnson", 35),
            ("Chicco Baby Monitor", "Chicco", 499), ("Fisher Price Bouncer", "Fisher Price", 349),
        ],
    },
    "Grocery": {
        "Snacks": [
            ("Pringles Original 200g", "Pringles", 15), ("Lays Classic 150g", "Lays", 12),
            ("Oreo Cookies 300g", "Oreo", 18), ("KitKat Chunky 4 Pack", "Nestle", 22),
            ("Nutella 750g", "Ferrero", 35),
        ],
        "Beverages": [
            ("Red Bull 4 Pack", "Red Bull", 35), ("Lipton Green Tea 100 Bags", "Lipton", 25),
            ("Nescafe Gold 200g", "Nescafe", 45), ("Minute Maid Orange 1L", "Coca Cola", 12),
        ],
        "Health Food": [
            ("Quaker Oats 1kg", "Quaker", 25), ("Organic Honey 500g", "Sidr", 89),
            ("Chia Seeds 500g", "Naturya", 45), ("Almond Butter 340g", "Meridian", 65),
        ],
    },
    "Smart Home": {
        "Security": [
            ("Arlo Pro 4 Camera", "Arlo", 899), ("Eufy Security Camera", "Eufy", 499),
            ("Yale Smart Lock", "Yale", 799), ("August Smart Lock", "August", 699),
        ],
        "Lighting": [
            ("LIFX Smart Bulb", "LIFX", 149), ("Govee LED Strip 5m", "Govee", 99),
            ("Nanoleaf Shapes", "Nanoleaf", 499), ("TP-Link Smart Plug", "TP-Link", 79),
        ],
    },
}

# Generate 3000+ products with variations
generated = []
counter = 1000  # Start ID after our existing 57

for category, subcategories in catalog.items():
    for subcategory, items in subcategories.items():
        for base_name, brand, base_price in items:
            # Generate 5 variations per product = 3000+ total
            variants = [
                ("", 1.0, 4.5),
                ("Pro", 1.3, 4.7),
                ("Lite", 0.75, 4.2),
                ("Special Edition", 1.5, 4.8),
                ("Value Pack", 1.2, 4.4),
            ]
            for suffix, price_mult, rating in variants:
                name = f"{base_name} {suffix}".strip()
                price = round(base_price * price_mult, 2)
                stock = random.randint(0, 100)
                description = f"{name} by {brand} — premium {subcategory.lower()} product for everyday use"
                pid = f"GEN{counter:04d}"
                generated.append((pid, name, category, subcategory, price, rating, stock, brand, description))
                counter += 1

print(f"Inserting {len(generated)} generated products...")

insert_sql = """
    INSERT IGNORE INTO products (id, name, category, subcategory, price, rating, stock, brand, description)
    VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s)
"""
cursor.executemany(insert_sql, generated)
conn.commit()

# Verify
cursor.execute("SELECT COUNT(*) FROM products")
total = cursor.fetchone()[0]
print(f"✅ Total products in MySQL: {total}")

cursor.close()
conn.close()