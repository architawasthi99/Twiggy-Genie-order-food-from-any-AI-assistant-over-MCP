
from sqlalchemy import func

from app.database import SessionLocal
from app.models.catalog import Restaurant, Dish


db = SessionLocal()

try:
    print("\n========== TWIGGY GENIE DATA VERIFICATION ==========")

    print("\nRESTAURANTS")
    print("Total:", db.query(Restaurant).count())
    print(
        "With coordinates:",
        db.query(Restaurant).filter(
            Restaurant.latitude.isnot(None),
            Restaurant.longitude.isnot(None)
        ).count()
    )
    print(
        "With opening hours:",
        db.query(Restaurant).filter(
            Restaurant.open_hours.isnot(None)
        ).count()
    )

    print("\nDISHES")
    print("Total:", db.query(Dish).count())

    print("\nDietary categories:")
    categories = (
        db.query(Dish.veg_type, func.count(Dish.id))
        .group_by(Dish.veg_type)
        .all()
    )

    for category, count in categories:
        print(f"{category}: {count}")

    print(
        "\nJain-friendly dishes:",
        db.query(Dish).filter(
            Dish.jain_friendly.is_(True)
        ).count()
    )

    print(
        "Dishes with allergen information:",
        db.query(Dish).filter(
            Dish.allergens.isnot(None)
        ).count()
    )

    print(
        "Dishes with spice information:",
        db.query(Dish).filter(
            Dish.spice_level.isnot(None)
        ).count()
    )

    print(
        "Dishes with preparation time:",
        db.query(Dish).filter(
            Dish.prep_minutes.isnot(None)
        ).count()
    )

    print("\nSample dish:")
    dish = db.query(Dish).first()

    if dish:
        print("Name:", dish.name)
        print("Price:", dish.price)
        print("Diet:", dish.veg_type)
        print("Jain friendly:", dish.jain_friendly)
        print("Allergens:", dish.allergens)
        print("Spice level:", dish.spice_level)
        print("Preparation time:", dish.prep_minutes)
        print("Rating:", dish.rating)

    print("\n===================================================")

finally:
    db.close()
