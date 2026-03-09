"""
Seed the database with sample Indian e-commerce products and price history.
Run from project root: python -m backend.seed
"""
import sys
from decimal import Decimal
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from backend.database import Base, SessionLocal, engine, run_schema_migrations
from backend.models import PlatformEnum, PriceHistory, Product, User

PRODUCTS = [
    # ── Fresh Fruits ─────────────────────────────────────────────────────────
    {
        "name": "Fresh Banana Robusta 1 Dozen",
        "brand": "Fresh Harvest",
        "category": "Fresh Fruits",
        "description": "Farm-fresh robusta banana, naturally ripened, rich in potassium",
        "prices": {"blinkit": (49, 0), "zepto": (45, 0), "instamart": (52, 0)},
    },
    {
        "name": "Fresh Strawberry 250g Punnet",
        "brand": "Fresh Harvest",
        "category": "Fresh Fruits",
        "description": "Fresh red strawberries, sweet and juicy, great for smoothies",
        "prices": {"blinkit": (89, 0), "zepto": (85, 0), "instamart": (92, 0)},
    },
    {
        "name": "Fresh Apple Shimla 1kg",
        "brand": "Fresh Harvest",
        "category": "Fresh Fruits",
        "description": "Crisp Shimla apples, naturally sweet, fresh fruit from Himachal Pradesh",
        "prices": {"blinkit": (149, 0), "zepto": (145, 0), "instamart": (155, 0)},
    },
    {
        "name": "Fresh Mango Alphonso 1kg",
        "brand": "Fresh Harvest",
        "category": "Fresh Fruits",
        "description": "Premium Alphonso mangoes, the king of fruits, rich and aromatic",
        "prices": {"blinkit": (249, 0), "zepto": (239, 0), "instamart": (259, 0)},
    },
    {
        "name": "Fresh Grapes Green Seedless 500g",
        "brand": "Fresh Harvest",
        "category": "Fresh Fruits",
        "description": "Juicy green seedless grapes, fresh fruit, great for snacking",
        "prices": {"blinkit": (79, 0), "zepto": (75, 0), "instamart": (82, 0)},
    },
    {
        "name": "Fresh Orange Nagpur 1kg",
        "brand": "Fresh Harvest",
        "category": "Fresh Fruits",
        "description": "Sweet Nagpur oranges, full of Vitamin C, easy to peel fresh fruit",
        "prices": {"blinkit": (99, 0), "zepto": (95, 0), "instamart": (105, 0)},
    },
    {
        "name": "Fresh Papaya 1kg",
        "brand": "Fresh Harvest",
        "category": "Fresh Fruits",
        "description": "Ripe papaya fruit, rich in digestive enzymes and Vitamin A",
        "prices": {"blinkit": (59, 0), "zepto": (55, 0), "instamart": (62, 0)},
    },
    {
        "name": "Fresh Pomegranate 2 Pieces",
        "brand": "Fresh Harvest",
        "category": "Fresh Fruits",
        "description": "Juicy pomegranate fruit, rich in antioxidants, ruby red arils",
        "prices": {"blinkit": (119, 0), "zepto": (115, 0), "instamart": (125, 0)},
    },
    {
        "name": "Fresh Kiwi 6 Pieces",
        "brand": "Fresh Harvest",
        "category": "Fresh Fruits",
        "description": "Green kiwi fruit, tangy and sweet, high in Vitamin C and fibre",
        "prices": {"blinkit": (129, 0), "zepto": (125, 0), "instamart": (135, 0)},
    },
    {
        "name": "Fresh Pineapple 1 Piece",
        "brand": "Fresh Harvest",
        "category": "Fresh Fruits",
        "description": "Sweet tropical pineapple fruit, great for juicing and desserts",
        "prices": {"blinkit": (79, 0), "zepto": (75, 0), "instamart": (85, 0)},
    },
    {
        "name": "Fresh Watermelon 1 Piece (2-3kg)",
        "brand": "Fresh Harvest",
        "category": "Fresh Fruits",
        "description": "Juicy seedless watermelon, refreshing summer fruit, 2-3kg",
        "prices": {"blinkit": (149, 0), "zepto": (139, 0), "instamart": (159, 0)},
    },
    {
        "name": "Fresh Guava 500g",
        "brand": "Fresh Harvest",
        "category": "Fresh Fruits",
        "description": "Fresh guava fruit, high in Vitamin C and dietary fibre",
        "prices": {"blinkit": (49, 0), "zepto": (45, 0), "instamart": (52, 0)},
    },

    # ── Protein Supplements ──────────────────────────────────────────────────
    {
        "name": "MuscleBlaze Whey Gold Protein 1kg - Rich Chocolate",
        "brand": "MuscleBlaze",
        "category": "Protein Supplements",
        "description": "25g protein per serving, 5.5g BCAA, whey protein isolate blend",
        "prices": {"amazon": (2199, 18), "blinkit": (2299, 10), "zepto": (2249, 12), "instamart": (2350, 5)},
    },
    {
        "name": "MyProtein Impact Whey Protein 1kg - Vanilla",
        "brand": "MyProtein",
        "category": "Protein Supplements",
        "description": "21g protein, 4.5g BCAA per serving, low sugar whey concentrate",
        "prices": {"amazon": (1799, 25), "blinkit": (1899, 20), "zepto": (1850, 22)},
    },
    {
        "name": "Oziva Plant Protein & Herbs Vanilla Almond 500g",
        "brand": "Oziva",
        "category": "Protein Supplements",
        "description": "Plant-based protein 26g per serve, pea + brown rice protein, herbs",
        "prices": {"amazon": (1399, 20), "blinkit": (1449, 15), "zepto": (1399, 20)},
    },
    {
        "name": "Protinex Original Nutrition Drink 400g",
        "brand": "Protinex",
        "category": "Protein Supplements",
        "description": "High protein nutrition supplement, 16g protein per serving",
        "prices": {"amazon": (399, 15), "blinkit": (419, 8), "zepto": (409, 12), "instamart": (425, 5)},
    },
    {
        "name": "Ensure Complete Balanced Nutrition Chocolate 400g",
        "brand": "Abbott",
        "category": "Protein Supplements",
        "description": "Complete adult nutrition, 11g protein, 28 vitamins and minerals",
        "prices": {"amazon": (699, 10), "blinkit": (729, 5), "zepto": (715, 8), "instamart": (745, 3)},
    },
    {
        "name": "Avatar Nutrition Whey Protein Isolate 1kg - Chocolate Fudge",
        "brand": "Avatar Nutrition",
        "category": "Protein Supplements",
        "description": "Whey protein isolate, 27g protein per serving, low carb, NSF certified",
        "prices": {"amazon": (1999, 20), "blinkit": (2099, 15), "zepto": (2049, 18)},
    },
    {
        "name": "NakPro Perform Whey Protein Concentrate 1kg - Chocolate",
        "brand": "NakPro",
        "category": "Protein Supplements",
        "description": "24g whey protein per serving, informed sport certified, natural flavour",
        "prices": {"amazon": (1499, 25), "blinkit": (1599, 18), "zepto": (1549, 22)},
    },
    {
        "name": "The Whole Truth Whey Protein 1kg - Chocolate Fudge",
        "brand": "The Whole Truth",
        "category": "Protein Supplements",
        "description": "Clean label whey protein, no artificial sweeteners, 24g protein per serving",
        "prices": {"amazon": (1999, 15), "blinkit": (2099, 10), "zepto": (2049, 12)},
    },
    {
        "name": "Optimum Nutrition Gold Standard 100% Whey 2lb - Double Rich Chocolate",
        "brand": "Optimum Nutrition",
        "category": "Protein Supplements",
        "description": "Gold standard whey protein, 24g protein, 5.5g BCAA, globally trusted brand",
        "prices": {"amazon": (3299, 10), "blinkit": (3399, 5), "zepto": (3349, 7)},
    },
    {
        "name": "As-It-Is Atom Whey Protein 1kg - Unflavoured",
        "brand": "As-It-Is",
        "category": "Protein Supplements",
        "description": "Unflavoured whey protein concentrate, 80% protein, no additives or fillers",
        "prices": {"amazon": (1299, 20), "blinkit": (1349, 15), "zepto": (1319, 18)},
    },
    {
        "name": "Big Muscles Nutrition Xtreme Whey Protein 2kg - Chocolate",
        "brand": "Big Muscles Nutrition",
        "category": "Protein Supplements",
        "description": "24g whey protein blend, 5g BCAA, 4g glutamine, digestive enzymes",
        "prices": {"amazon": (2499, 22), "blinkit": (2599, 18), "zepto": (2549, 20)},
    },
    {
        "name": "Nutrova Whey Protein Isolate 900g - Vanilla",
        "brand": "Nutrova",
        "category": "Protein Supplements",
        "description": "Whey protein isolate, 26g protein, no added sugar, lactose-free formula",
        "prices": {"amazon": (2199, 18), "blinkit": (2299, 12), "zepto": (2249, 15)},
    },
    {
        "name": "Fuel One Whey Protein 1kg - Coffee",
        "brand": "Fuel One",
        "category": "Protein Supplements",
        "description": "Micro-filtered whey protein, 24g protein, great for muscle recovery",
        "prices": {"amazon": (1699, 20), "blinkit": (1799, 15), "zepto": (1749, 17)},
    },

    # ── Health Drinks ────────────────────────────────────────────────────────
    {
        "name": "Horlicks Health & Nutrition Drink Classic Malt 1kg",
        "brand": "Horlicks",
        "category": "Health Drinks",
        "description": "Health drink with 23 vital nutrients, supports height and immunity",
        "prices": {"amazon": (399, 8), "blinkit": (419, 3), "zepto": (409, 5), "instamart": (415, 4)},
    },
    {
        "name": "Bournvita Chocolate Health Drink 1kg",
        "brand": "Cadbury",
        "category": "Health Drinks",
        "description": "Cadbury Bournvita with vitamins, minerals and real cocoa",
        "prices": {"amazon": (349, 12), "blinkit": (365, 7), "zepto": (355, 10), "instamart": (370, 5)},
    },
    {
        "name": "Complan Nutrition & Health Drink Chocolate 500g",
        "brand": "Complan",
        "category": "Health Drinks",
        "description": "100% milk protein, 34 vital nutrients, supports growth",
        "prices": {"amazon": (299, 10), "blinkit": (315, 5), "zepto": (305, 8), "instamart": (320, 3)},
    },
    {
        "name": "Milo Energy Drink 400g Tin",
        "brand": "Milo",
        "category": "Health Drinks",
        "description": "Malted cocoa drink, fortified with vitamins and minerals",
        "prices": {"amazon": (349, 5), "blinkit": (339, 8), "instamart": (345, 6)},
    },
    {
        "name": "Ovaltine Classic Malt Chocolate Drink 400g",
        "brand": "Ovaltine",
        "category": "Health Drinks",
        "description": "Classic malted drink with vitamins A, C, D and Iron",
        "prices": {"amazon": (279, 8), "blinkit": (295, 3), "zepto": (285, 6)},
    },

    # ── Dairy & Yogurt ───────────────────────────────────────────────────────
    {
        "name": "Epigamia Greek Yogurt Strawberry 90g",
        "brand": "Epigamia",
        "category": "Dairy & Yogurt",
        "description": "High protein Greek yogurt, no preservatives, 6g protein per serving",
        "prices": {"amazon": (55, 0), "blinkit": (52, 5), "zepto": (50, 8), "instamart": (54, 2)},
    },
    {
        "name": "Milky Mist Skyr Yogurt 700g Tub",
        "brand": "Milky Mist",
        "category": "Dairy & Yogurt",
        "description": "Icelandic-style skyr, high protein low fat, 10g protein per 100g",
        "prices": {"amazon": (299, 5), "blinkit": (289, 8), "zepto": (279, 12), "instamart": (295, 6)},
    },
    {
        "name": "Amul Taaza Homogenised Toned Milk 1 Litre Tetra Pack",
        "brand": "Amul",
        "category": "Dairy & Milk",
        "description": "Toned milk 3% fat, homogenised, pasteurised, UHT processed",
        "prices": {"amazon": (68, 0), "blinkit": (65, 0), "zepto": (65, 0), "instamart": (66, 0)},
    },
    {
        "name": "Amul Gold Full Cream Milk 1 Litre Tetra Pack",
        "brand": "Amul",
        "category": "Dairy & Milk",
        "description": "Full cream milk with 6% fat, rich and creamy taste",
        "prices": {"amazon": (78, 0), "blinkit": (75, 0), "zepto": (75, 0), "instamart": (76, 0)},
    },
    {
        "name": "Amul Pure Ghee 1 Litre Tin",
        "brand": "Amul",
        "category": "Dairy & Ghee",
        "description": "Pure cow ghee, pasteurised, rich aroma and taste",
        "prices": {"amazon": (595, 5), "blinkit": (605, 2), "zepto": (599, 4), "instamart": (610, 0)},
    },
    {
        "name": "Mother Dairy Cow Ghee 1 Litre",
        "brand": "Mother Dairy",
        "category": "Dairy & Ghee",
        "description": "Pure cow ghee, rich in vitamins A, D, E and K",
        "prices": {"amazon": (579, 5), "blinkit": (590, 2), "zepto": (585, 3), "instamart": (595, 0)},
    },
    {
        "name": "Amul Butter Unsalted 500g",
        "brand": "Amul",
        "category": "Dairy & Butter",
        "description": "Unsalted white butter made from pasteurised cream",
        "prices": {"amazon": (245, 3), "blinkit": (250, 0), "zepto": (248, 2), "instamart": (252, 0)},
    },
    {
        "name": "Verka Paneer 200g",
        "brand": "Verka",
        "category": "Dairy & Paneer",
        "description": "Fresh soft paneer, made from pure cow milk, 200g block",
        "prices": {"blinkit": (89, 0), "zepto": (85, 5), "instamart": (92, 0)},
    },
    {
        "name": "Nestle Munch Slim Greek Yogurt 90g",
        "brand": "Nestle",
        "category": "Dairy & Yogurt",
        "description": "Low fat Greek yogurt, 10g protein, no added sugar",
        "prices": {"amazon": (45, 0), "blinkit": (42, 5), "zepto": (40, 8), "instamart": (44, 2)},
    },

    # ── Staples – Rice, Dal, Atta ────────────────────────────────────────────
    {
        "name": "India Gate Classic Basmati Rice 5kg",
        "brand": "India Gate",
        "category": "Rice & Grains",
        "description": "Long grain premium basmati rice, aged for extra aroma",
        "prices": {"amazon": (499, 5), "blinkit": (519, 2), "zepto": (509, 3), "instamart": (525, 0)},
    },
    {
        "name": "Daawat Rozana Basmati Rice 5kg",
        "brand": "Daawat",
        "category": "Rice & Grains",
        "description": "Everyday basmati rice, long grain, naturally aged",
        "prices": {"amazon": (399, 8), "blinkit": (415, 3), "zepto": (405, 5), "instamart": (420, 2)},
    },
    {
        "name": "Aashirvaad Whole Wheat Atta 10kg",
        "brand": "Aashirvaad",
        "category": "Flour & Atta",
        "description": "Whole wheat atta, made from best quality wheat, 10kg pack",
        "prices": {"amazon": (369, 5), "blinkit": (379, 2), "zepto": (375, 3), "instamart": (385, 0)},
    },
    {
        "name": "Pillsbury Chakki Fresh Atta 10kg",
        "brand": "Pillsbury",
        "category": "Flour & Atta",
        "description": "Freshly milled chakki atta, 100% whole wheat, no maida",
        "prices": {"amazon": (355, 5), "blinkit": (365, 2), "zepto": (360, 3), "instamart": (370, 0)},
    },
    {
        "name": "Tata Sampann Moong Dal Dhuli 1kg",
        "brand": "Tata Sampann",
        "category": "Dal & Pulses",
        "description": "Unpolished split moong dal, high protein, quick cooking",
        "prices": {"amazon": (169, 5), "blinkit": (175, 2), "zepto": (172, 3), "instamart": (179, 0)},
    },
    {
        "name": "Tata Sampann Arhar Toor Dal 1kg",
        "brand": "Tata Sampann",
        "category": "Dal & Pulses",
        "description": "Unpolished toor dal, high protein and fibre, 1kg pack",
        "prices": {"amazon": (179, 5), "blinkit": (185, 2), "zepto": (182, 3), "instamart": (189, 0)},
    },
    {
        "name": "24 Mantra Organic Red Masoor Dal 500g",
        "brand": "24 Mantra",
        "category": "Dal & Pulses",
        "description": "Certified organic red lentils, no pesticides, high protein",
        "prices": {"amazon": (119, 8), "blinkit": (125, 3), "zepto": (122, 5), "instamart": (129, 0)},
    },

    # ── Cooking Oils ─────────────────────────────────────────────────────────
    {
        "name": "Saffola Active Blended Edible Oil 5L",
        "brand": "Saffola",
        "category": "Cooking Oil",
        "description": "Heart healthy blend of rice bran and soybean oil, rich in MUFA",
        "prices": {"amazon": (849, 10), "blinkit": (879, 5), "instamart": (869, 8)},
    },
    {
        "name": "Fortune Sunlite Refined Sunflower Oil 5L",
        "brand": "Fortune",
        "category": "Cooking Oil",
        "description": "Refined sunflower oil, light and healthy, high smoke point",
        "prices": {"amazon": (749, 8), "blinkit": (769, 3), "zepto": (759, 5), "instamart": (779, 2)},
    },
    {
        "name": "Patanjali Cow Ghee 1kg",
        "brand": "Patanjali",
        "category": "Cooking Oil",
        "description": "Pure desi cow ghee, made by traditional method",
        "prices": {"amazon": (499, 8), "blinkit": (515, 3), "zepto": (505, 5), "instamart": (520, 2)},
    },
    {
        "name": "Dabur Cold Pressed Mustard Oil 1L",
        "brand": "Dabur",
        "category": "Cooking Oil",
        "description": "Kachchi ghani pure mustard oil, rich pungent flavour",
        "prices": {"amazon": (189, 5), "blinkit": (195, 2), "zepto": (192, 3), "instamart": (199, 0)},
    },

    # ── Tea & Coffee ─────────────────────────────────────────────────────────
    {
        "name": "Tata Tea Gold 500g",
        "brand": "Tata Tea",
        "category": "Tea & Coffee",
        "description": "Premium blend with long whole leaf, strong tea with golden colour",
        "prices": {"amazon": (249, 5), "blinkit": (259, 2), "zepto": (255, 3), "instamart": (265, 0)},
    },
    {
        "name": "Red Label Natural Care Tea 500g",
        "brand": "Brooke Bond",
        "category": "Tea & Coffee",
        "description": "Tea with 5 natural Ayurvedic ingredients for immunity",
        "prices": {"amazon": (229, 8), "blinkit": (239, 3), "zepto": (235, 5), "instamart": (245, 2)},
    },
    {
        "name": "Nescafe Classic Instant Coffee 200g",
        "brand": "Nestle",
        "category": "Tea & Coffee",
        "description": "100% pure coffee, rich aroma and great taste",
        "prices": {"amazon": (489, 5), "blinkit": (499, 2), "zepto": (495, 3), "instamart": (509, 0)},
    },
    {
        "name": "Bru Gold Instant Coffee 200g",
        "brand": "Bru",
        "category": "Tea & Coffee",
        "description": "Instant coffee with rich taste, 100% pure coffee",
        "prices": {"amazon": (409, 8), "blinkit": (419, 3), "zepto": (415, 5), "instamart": (425, 2)},
    },
    {
        "name": "Tetley Green Tea Lemon & Honey 50 Bags",
        "brand": "Tetley",
        "category": "Tea & Coffee",
        "description": "Green tea with natural lemon and honey, antioxidant rich",
        "prices": {"amazon": (179, 10), "blinkit": (189, 5), "zepto": (185, 7), "instamart": (195, 3)},
    },

    # ── Biscuits & Snacks ────────────────────────────────────────────────────
    {
        "name": "Parle-G Original Glucose Biscuits 800g",
        "brand": "Parle",
        "category": "Biscuits & Cookies",
        "description": "India's favourite glucose biscuit, energy and nutrition",
        "prices": {"amazon": (79, 0), "blinkit": (80, 0), "zepto": (79, 0), "instamart": (80, 0)},
    },
    {
        "name": "Britannia Good Day Butter Cookies 600g",
        "brand": "Britannia",
        "category": "Biscuits & Cookies",
        "description": "Rich butter cookies with cashew and almond flavour",
        "prices": {"amazon": (139, 5), "blinkit": (145, 2), "zepto": (142, 3), "instamart": (149, 0)},
    },
    {
        "name": "Yoga Bar Multigrain Energy Bar Dark Chocolate (Pack of 6)",
        "brand": "Yoga Bar",
        "category": "Healthy Snacks",
        "description": "10g protein, no maida, real dark chocolate, high fibre energy bar",
        "prices": {"amazon": (375, 15), "blinkit": (360, 20), "zepto": (355, 22), "instamart": (370, 17)},
    },
    {
        "name": "RiteBite Max Protein Choco Almond Bar 67g",
        "brand": "RiteBite",
        "category": "Healthy Snacks",
        "description": "20g protein bar, low sugar, 367 kcal, chocolate almond flavour",
        "prices": {"amazon": (99, 10), "blinkit": (95, 14), "zepto": (92, 18)},
    },
    {
        "name": "Haldirams Aloo Bhujia 400g",
        "brand": "Haldirams",
        "category": "Namkeen & Snacks",
        "description": "Classic crispy aloo bhujia, made with potato and spices",
        "prices": {"amazon": (149, 5), "blinkit": (155, 2), "zepto": (152, 3), "instamart": (159, 0)},
    },
    {
        "name": "Haldirams Mixture 400g",
        "brand": "Haldirams",
        "category": "Namkeen & Snacks",
        "description": "Classic Indian snack mix with sev, dal, nuts and spices",
        "prices": {"amazon": (149, 5), "blinkit": (155, 2), "zepto": (152, 3), "instamart": (159, 0)},
    },
    {
        "name": "Lay's India's Magic Masala Chips 78g",
        "brand": "Lay's",
        "category": "Chips & Crisps",
        "description": "Thin & crispy potato chips with India's magic masala spice",
        "prices": {"amazon": (30, 0), "blinkit": (30, 0), "zepto": (28, 7), "instamart": (30, 0)},
    },
    {
        "name": "Slurrp Farm No Maida Millet Choco Munch 150g",
        "brand": "Slurrp Farm",
        "category": "Healthy Snacks",
        "description": "Millet-based breakfast cereal, no maida, low sugar, kids-friendly",
        "prices": {"amazon": (180, 5), "instamart": (175, 8), "zepto": (170, 10)},
    },

    # ── Dry Fruits & Nuts ────────────────────────────────────────────────────
    {
        "name": "Happilo Premium Roasted Mixed Nuts 200g",
        "brand": "Happilo",
        "category": "Dry Fruits & Nuts",
        "description": "Lightly salted mixed nuts: cashew, almond, peanut, pista blend",
        "prices": {"amazon": (249, 12), "blinkit": (239, 16), "zepto": (229, 20), "instamart": (244, 14)},
    },
    {
        "name": "Nutraj Premium Californian Almonds 500g",
        "brand": "Nutraj",
        "category": "Dry Fruits & Nuts",
        "description": "Premium Californian almonds, rich in Vitamin E and healthy fats",
        "prices": {"amazon": (499, 10), "blinkit": (519, 5), "zepto": (509, 7), "instamart": (525, 3)},
    },
    {
        "name": "Rostaa Roasted Cashews Lightly Salted 200g",
        "brand": "Rostaa",
        "category": "Dry Fruits & Nuts",
        "description": "Premium roasted W320 cashews, lightly salted, no added oil",
        "prices": {"amazon": (299, 8), "blinkit": (309, 3), "zepto": (305, 5), "instamart": (315, 2)},
    },
    {
        "name": "Tulsi Seedless Green Raisins 250g",
        "brand": "Tulsi",
        "category": "Dry Fruits & Nuts",
        "description": "Natural sun-dried seedless green raisins, rich in iron and fibre",
        "prices": {"amazon": (129, 5), "blinkit": (135, 2), "zepto": (132, 3), "instamart": (139, 0)},
    },

    # ── Spices & Masalas ─────────────────────────────────────────────────────
    {
        "name": "MDH Deggi Mirch 500g",
        "brand": "MDH",
        "category": "Spices & Masalas",
        "description": "Blend of red chillies for colour and flavour, the MDH classic",
        "prices": {"amazon": (189, 5), "blinkit": (195, 2), "zepto": (192, 3), "instamart": (199, 0)},
    },
    {
        "name": "Everest Kitchen King Masala 200g",
        "brand": "Everest",
        "category": "Spices & Masalas",
        "description": "All-purpose Indian spice blend for curries and gravies",
        "prices": {"amazon": (149, 5), "blinkit": (155, 2), "zepto": (152, 3), "instamart": (159, 0)},
    },
    {
        "name": "Catch Turmeric (Haldi) Powder 200g",
        "brand": "Catch",
        "category": "Spices & Masalas",
        "description": "Pure turmeric powder, high curcumin content, bright yellow colour",
        "prices": {"amazon": (89, 5), "blinkit": (92, 2), "zepto": (90, 3), "instamart": (95, 0)},
    },

    # ── Ready to Eat ─────────────────────────────────────────────────────────
    {
        "name": "Maggi 2-Minute Noodles Masala 12 Pack",
        "brand": "Nestle",
        "category": "Instant Noodles",
        "description": "India's favourite instant noodles with masala tastemaker, 12 pack",
        "prices": {"amazon": (179, 5), "blinkit": (185, 2), "zepto": (182, 3), "instamart": (189, 0)},
    },
    {
        "name": "Yippee Mood Masala Noodles 70g (Pack of 8)",
        "brand": "Sunfeast",
        "category": "Instant Noodles",
        "description": "Sunfeast Yippee noodles with mood masala, no MSG",
        "prices": {"amazon": (99, 8), "blinkit": (105, 3), "zepto": (102, 5), "instamart": (109, 0)},
    },
    {
        "name": "Haldirams Pav Bhaji Ready to Eat 300g",
        "brand": "Haldirams",
        "category": "Ready to Eat",
        "description": "Ready to eat pav bhaji, authentic Mumbai street food taste",
        "prices": {"amazon": (99, 5), "blinkit": (105, 2), "zepto": (102, 3), "instamart": (109, 0)},
    },
    {
        "name": "MTR Poha Breakfast Mix 500g",
        "brand": "MTR",
        "category": "Ready to Eat",
        "description": "Instant poha mix, ready in 5 minutes, authentic Maharashtrian taste",
        "prices": {"amazon": (89, 5), "blinkit": (95, 2), "zepto": (92, 3), "instamart": (99, 0)},
    },

    # ── Health & Wellness ────────────────────────────────────────────────────
    {
        "name": "Dabur Honey 1kg",
        "brand": "Dabur",
        "category": "Health & Wellness",
        "description": "100% pure honey, no sugar adulteration, NMR tested",
        "prices": {"amazon": (349, 8), "blinkit": (359, 3), "zepto": (355, 5), "instamart": (369, 2)},
    },
    {
        "name": "Dabur Chyawanprash 1kg",
        "brand": "Dabur",
        "category": "Health & Wellness",
        "description": "Ayurvedic health supplement with 41 herbs, boosts immunity",
        "prices": {"amazon": (349, 10), "blinkit": (365, 5), "zepto": (355, 8), "instamart": (375, 3)},
    },
    {
        "name": "Himalaya Ashwagandha Tablets 60 Tabs",
        "brand": "Himalaya",
        "category": "Health & Wellness",
        "description": "Adaptogenic herb for stress relief and vitality, 60 tablets",
        "prices": {"amazon": (249, 10), "blinkit": (259, 5), "zepto": (255, 7), "instamart": (265, 3)},
    },
    {
        "name": "Himalaya Triphala Tablets 60 Tabs",
        "brand": "Himalaya",
        "category": "Health & Wellness",
        "description": "Ayurvedic digestive supplement with amalaki, bibhitaki and haritaki, supports gut health",
        "prices": {"amazon": (129, 8), "blinkit": (135, 3), "zepto": (132, 5), "instamart": (139, 0)},
    },
    {
        "name": "Patanjali Amla Juice 1 Litre",
        "brand": "Patanjali",
        "category": "Health & Wellness",
        "description": "Natural amla juice, rich in Vitamin C, boosts immunity",
        "prices": {"amazon": (99, 5), "blinkit": (105, 2), "zepto": (102, 3), "instamart": (109, 0)},
    },
    {
        "name": "HealthKart Vitamin C 1000mg Tablets 60 Count",
        "brand": "HealthKart",
        "category": "Vitamins & Supplements",
        "description": "Vitamin C with Zinc, antioxidant support, 1000mg per tablet",
        "prices": {"amazon": (349, 15), "blinkit": (369, 8), "zepto": (359, 12)},
    },
    {
        "name": "HealthKart Omega 3 Fish Oil 60 Softgels",
        "brand": "HealthKart",
        "category": "Vitamins & Supplements",
        "description": "1000mg Omega 3 with EPA and DHA, heart and brain health",
        "prices": {"amazon": (449, 12), "blinkit": (469, 5), "zepto": (459, 8)},
    },
    {
        "name": "Carbamide Forte Vitamin D3 + K2 Tablets 120 Count",
        "brand": "Carbamide Forte",
        "category": "Vitamins & Supplements",
        "description": "Vitamin D3 2000 IU with K2, bone health and immunity support",
        "prices": {"amazon": (399, 15), "blinkit": (419, 8), "zepto": (409, 10)},
    },

    # ── Skincare & Personal Care ──────────────────────────────────────────────
    {
        "name": "Mamaearth Vitamin C Face Wash 100ml",
        "brand": "Mamaearth",
        "category": "Skincare",
        "description": "Vitamin C & turmeric face wash for skin brightening, no SLS/SLES",
        "prices": {"amazon": (249, 20), "blinkit": (269, 10), "zepto": (259, 15)},
    },
    {
        "name": "Himalaya Purifying Neem Face Wash 200ml",
        "brand": "Himalaya",
        "category": "Skincare",
        "description": "Neem and turmeric face wash, prevents pimples and acne",
        "prices": {"amazon": (149, 10), "blinkit": (155, 5), "zepto": (152, 7), "instamart": (159, 3)},
    },
    {
        "name": "Dove Intense Repair Shampoo 650ml",
        "brand": "Dove",
        "category": "Hair Care",
        "description": "Nourishing shampoo for damaged hair, with keratin actives",
        "prices": {"amazon": (349, 10), "blinkit": (365, 5), "zepto": (355, 8), "instamart": (375, 3)},
    },
    {
        "name": "Pantene Advanced Hairfall Solution Shampoo 650ml",
        "brand": "Pantene",
        "category": "Hair Care",
        "description": "Anti-hairfall shampoo with Pro-V formula, strengthens hair roots",
        "prices": {"amazon": (329, 12), "blinkit": (345, 6), "zepto": (339, 8), "instamart": (355, 4)},
    },
    {
        "name": "Colgate Strong Teeth Toothpaste 300g",
        "brand": "Colgate",
        "category": "Oral Care",
        "description": "Strengthens teeth with Calcium and Amino Fluoride, fights cavities",
        "prices": {"amazon": (109, 5), "blinkit": (115, 2), "zepto": (112, 3), "instamart": (119, 0)},
    },
    {
        "name": "Oral-B Pro-Health All Rounder Toothbrush Pack of 3",
        "brand": "Oral-B",
        "category": "Oral Care",
        "description": "Criss-cross bristles remove up to 2x more plaque, pack of 3",
        "prices": {"amazon": (199, 10), "blinkit": (209, 5), "zepto": (205, 7), "instamart": (215, 3)},
    },
    {
        "name": "Dettol Original Soap 4 x 125g",
        "brand": "Dettol",
        "category": "Bath & Body",
        "description": "Germ protection soap with original pine fresh fragrance, pack of 4",
        "prices": {"amazon": (159, 8), "blinkit": (165, 3), "zepto": (162, 5), "instamart": (169, 2)},
    },
    {
        "name": "Lifebuoy Total 10 Handwash 500ml",
        "brand": "Lifebuoy",
        "category": "Bath & Body",
        "description": "Antibacterial handwash protects against 10 infection problems",
        "prices": {"amazon": (129, 5), "blinkit": (135, 2), "zepto": (132, 3), "instamart": (139, 0)},
    },

    # ── Baby & Kids ──────────────────────────────────────────────────────────
    {
        "name": "Nestle Cerelac Wheat Apple 300g Stage 2",
        "brand": "Nestle",
        "category": "Baby Food",
        "description": "Infant cereal with wheat and apple, stage 2 from 6 months",
        "prices": {"amazon": (239, 5), "blinkit": (249, 2), "zepto": (245, 3), "instamart": (255, 0)},
    },
    {
        "name": "Soulfull Ragi Bites Choco Fills 250g",
        "brand": "Soulfull",
        "category": "Healthy Snacks",
        "description": "Ragi-based choco fills, high fibre, no artificial colours",
        "prices": {"amazon": (120, 0), "blinkit": (115, 5), "instamart": (118, 2)},
    },

    # ── Beverages ────────────────────────────────────────────────────────────
    {
        "name": "Paper Boat Aamras Mango Juice 200ml (Pack of 12)",
        "brand": "Paper Boat",
        "category": "Juices & Beverages",
        "description": "100% real mango pulp drink, no artificial flavours or preservatives",
        "prices": {"amazon": (299, 10), "blinkit": (315, 5), "zepto": (309, 7), "instamart": (325, 3)},
    },
    {
        "name": "Real Fruit Power Apple Juice 1 Litre",
        "brand": "Dabur Real",
        "category": "Juices & Beverages",
        "description": "Apple fruit juice with real fruit pulp, no added preservatives",
        "prices": {"amazon": (99, 8), "blinkit": (105, 3), "zepto": (102, 5), "instamart": (109, 0)},
    },
    {
        "name": "Tropicana Orange Juice No Pulp 1 Litre",
        "brand": "Tropicana",
        "category": "Juices & Beverages",
        "description": "Pure squeezed orange juice, no sugar added, no preservatives",
        "prices": {"amazon": (149, 5), "blinkit": (155, 2), "zepto": (152, 3), "instamart": (159, 0)},
    },

    # ── Breakfast & Cereals ──────────────────────────────────────────────────
    {
        "name": "Kellogg's Corn Flakes Original 875g",
        "brand": "Kellogg's",
        "category": "Breakfast Cereals",
        "description": "Crispy corn flakes with 7 vitamins and minerals, high iron",
        "prices": {"amazon": (299, 10), "blinkit": (315, 5), "zepto": (309, 7), "instamart": (325, 3)},
    },
    {
        "name": "Quaker Oats 1kg Pouch",
        "brand": "Quaker",
        "category": "Breakfast Cereals",
        "description": "Wholegrain rolled oats, high in beta-glucan fibre, heart healthy",
        "prices": {"amazon": (199, 8), "blinkit": (209, 3), "zepto": (205, 5), "instamart": (215, 2)},
    },
    {
        "name": "Saffola Oats 1kg",
        "brand": "Saffola",
        "category": "Breakfast Cereals",
        "description": "100% whole grain oats, rich in beta-glucan, heart healthy",
        "prices": {"amazon": (189, 8), "blinkit": (199, 3), "zepto": (195, 5), "instamart": (209, 0)},
    },
    {
        "name": "Kellogg's Muesli Fruit Magic 500g",
        "brand": "Kellogg's",
        "category": "Breakfast Cereals",
        "description": "Whole grain muesli with real fruits and nuts, no added sugar",
        "prices": {"amazon": (299, 8), "blinkit": (315, 3), "zepto": (309, 5), "instamart": (325, 0)},
    },

    # ── Condiments & Sauces ──────────────────────────────────────────────────
    {
        "name": "Kissan Mixed Fruit Jam 1kg",
        "brand": "Kissan",
        "category": "Condiments & Spreads",
        "description": "Mixed fruit jam with real fruit pulp, classic breakfast spread",
        "prices": {"amazon": (199, 5), "blinkit": (209, 2), "zepto": (205, 3), "instamart": (215, 0)},
    },
    {
        "name": "Maggi Hot & Sweet Tomato Chilli Sauce 1kg",
        "brand": "Maggi",
        "category": "Condiments & Sauces",
        "description": "Tomato and chilli sauce, perfect with snacks and meals",
        "prices": {"amazon": (149, 8), "blinkit": (159, 3), "zepto": (155, 5), "instamart": (165, 2)},
    },
    {
        "name": "Veeba Tandoori Mayonnaise 300g",
        "brand": "Veeba",
        "category": "Condiments & Sauces",
        "description": "Eggless mayonnaise with tandoori spices, great with wraps and subs",
        "prices": {"amazon": (99, 10), "blinkit": (105, 5), "zepto": (102, 7), "instamart": (109, 3)},
    },

    # ── Sugar & Sweeteners ───────────────────────────────────────────────────
    {
        "name": "Madhur Pure & Hygienic Sugar 5kg",
        "brand": "Madhur",
        "category": "Sugar & Sweeteners",
        "description": "Fine grain refined white sugar, clean and hygienic processing",
        "prices": {"amazon": (229, 3), "blinkit": (239, 0), "zepto": (235, 2), "instamart": (245, 0)},
    },
    {
        "name": "Sugar Free Natura Low Calorie Sweetener 300 Pellets",
        "brand": "Sugar Free",
        "category": "Sugar & Sweeteners",
        "description": "Aspartame-based sweetener, zero calories, diabetic friendly",
        "prices": {"amazon": (149, 8), "blinkit": (159, 3), "zepto": (155, 5), "instamart": (165, 0)},
    },

    # ── Cleaning & Household ─────────────────────────────────────────────────
    {
        "name": "Vim Dishwash Gel Lemon 750ml",
        "brand": "Vim",
        "category": "Cleaning & Household",
        "description": "Lemon dishwash gel with active salt, removes tough grease",
        "prices": {"amazon": (89, 5), "blinkit": (95, 2), "zepto": (92, 3), "instamart": (99, 0)},
    },
    {
        "name": "Harpic Power Plus Original Toilet Cleaner 1L",
        "brand": "Harpic",
        "category": "Cleaning & Household",
        "description": "Kills 99.9% germs, removes tough stains and limescale",
        "prices": {"amazon": (139, 5), "blinkit": (149, 2), "zepto": (145, 3), "instamart": (155, 0)},
    },
    {
        "name": "Surf Excel Easy Wash Detergent Powder 3kg",
        "brand": "Surf Excel",
        "category": "Laundry",
        "description": "Gets tough stains out in less water, suitable for all machines",
        "prices": {"amazon": (349, 8), "blinkit": (365, 3), "zepto": (359, 5), "instamart": (375, 2)},
    },
    {
        "name": "Ariel Matic Top Load Detergent Powder 2kg",
        "brand": "Ariel",
        "category": "Laundry",
        "description": "Specially formulated for top load machines, removes 100 stains",
        "prices": {"amazon": (379, 10), "blinkit": (395, 5), "zepto": (389, 7), "instamart": (405, 3)},
    },
]


def seed() -> None:
    Base.metadata.create_all(bind=engine)
    run_schema_migrations()

    db = SessionLocal()
    try:
        # Create user if not exists
        user = db.query(User).filter(User.id == 1).first()
        if not user:
            user = User(id=1, email="user@example.com")
            db.add(user)
            db.commit()
            print("Created user id=1")
        else:
            print("User id=1 already exists")

        added = 0
        skipped = 0
        for data in PRODUCTS:
            existing = db.query(Product).filter(Product.name == data["name"]).first()
            if existing:
                skipped += 1
                continue

            product = Product(
                name=data["name"],
                brand=data["brand"],
                category=data["category"],
                description=data["description"],
            )
            db.add(product)
            db.commit()
            db.refresh(product)

            for platform_str, (price, discount) in data["prices"].items():
                history = PriceHistory(
                    product_id=product.id,
                    platform=PlatformEnum(platform_str),
                    price=Decimal(str(price)),
                    discount=Decimal(str(discount)),
                )
                db.add(history)

            db.commit()
            added += 1
            print(f"  + {data['name'][:60]}")

        total_products = db.query(Product).count()
        total_history = db.query(PriceHistory).count()
        print(f"\nDone. Added {added}, skipped {skipped} (already existed).")
        print(f"Total: {total_products} products, {total_history} price records.")
    finally:
        db.close()


if __name__ == "__main__":
    seed()
