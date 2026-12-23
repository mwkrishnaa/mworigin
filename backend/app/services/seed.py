from sqlalchemy.orm import Session

from app.models import AdPlacement, Category, Product
from app.services.builtin_apps import seed_builtin_apps
from app.services.trust_engine import ensure_product_identity

REFERENCE_CATEGORIES = [
    ("Clothing & Textiles", "apparel-textiles", "shirt", "Clothing, fabrics, uniforms and textile products"),
    ("Handicrafts & Artisans", "handicrafts-artisan", "palette", "Handmade, artisan and craft products"),
    ("Home & Kitchen", "home-kitchen", "home", "Homeware, cookware and furnishings"),
    ("Electronics", "electronics", "devices", "Consumer electronics and accessories"),
    ("Industrial Products", "industrial-supplies", "factory", "Tools, industrial inputs and supplies"),
    ("Machinery & Equipment", "machinery-equipment", "factory", "Machines, equipment and spares"),
    ("Agriculture", "agriculture", "basket", "Farm produce, inputs and agricultural supplies"),
    ("Building Materials", "building-materials", "home", "Construction and building materials"),
    ("Beauty & Personal Care", "beauty-personal-care", "sparkles", "Beauty, grooming and wellness"),
    ("Food & Grocery", "grocery-fmcg", "basket", "Food, grocery and fast-moving goods"),
    ("Wholesale & Distribution", "wholesale-distribution", "package", "Bulk and distribution-led catalogues"),
    ("Local Retail Shops", "local-retail-shops", "store", "Neighbourhood shops and local retail"),
    ("Packaging & Printing", "packaging-printing", "package", "Boxes, labels and print services"),
    ("Furniture", "furniture", "sofa", "Home and commercial furniture"),
    ("Toys & Gifts", "toys-gifts", "gift", "Toys, gifts and festive items"),
]

AD_PLACEMENTS = [
    ("marketplace_home", "Marketplace home", 4, 8, ["product", "seller"]),
    ("discover_products", "Product discovery", 3, 8, ["product"]),
    ("discover_sellers", "Supplier discovery", 2, 8, ["seller"]),
]


def seed_reference_data(db: Session) -> None:
    """Add missing reference categories without overwriting admin edits."""
    existing = {row.slug: row for row in db.query(Category).all()}
    for index, (name, slug, icon, description) in enumerate(REFERENCE_CATEGORIES):
        row = existing.get(slug)
        if row:
            continue
        db.add(
            Category(
                name=name,
                slug=slug,
                icon=icon,
                description=description,
                sort_order=index,
            )
        )
    db.commit()
    existing_placements = {
        row.key for row in db.query(AdPlacement.key).all()
    }
    for key, label, max_ads, organic_gap, formats in AD_PLACEMENTS:
        if key not in existing_placements:
            db.add(AdPlacement(
                key=key,
                label=label,
                enabled=True,
                max_ads=max_ads,
                organic_gap=organic_gap,
                allowed_formats=formats,
            ))
    db.commit()
    seed_builtin_apps(db)
    for product in db.query(Product).all():
        ensure_product_identity(db, product)
    db.commit()
