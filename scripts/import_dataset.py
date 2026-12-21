
import argparse
import json
from pathlib import Path

from sqlalchemy import select

from app.database import Base, engine, SessionLocal
from app.models.catalog import Restaurant, Dish
from app.models.user import User


def load_json(path: Path):
    with path.open("r", encoding="utf-8-sig") as file:
        data = json.load(file)

    if isinstance(data, list):
        return data

    if isinstance(data, dict):
        for key in ("restaurants", "dishes", "items", "data"):
            if isinstance(data.get(key), list):
                return data[key]
        return [data]

    raise ValueError(f"Unsupported JSON structure: {path}")


def import_dataset(dataset_dir: Path):
    restaurants_data = load_json(dataset_dir / "restaurants.json")
    dishes_data = load_json(dataset_dir / "dishes.json")

    Base.metadata.create_all(bind=engine)

    db = SessionLocal()

    restaurant_inserted = 0
    restaurant_updated = 0
    dish_inserted = 0
    dish_updated = 0
    skipped_dishes = 0

    try:
        restaurant_map = {}

        # Import restaurants first
        for item in restaurants_data:
            source_id = str(item["id"])

            restaurant = db.scalar(
                select(Restaurant).where(
                    Restaurant.source_id == source_id
                )
            )

            if restaurant is None:
                restaurant = Restaurant(
                    source_id=source_id,
                    name=item["name"],
                )
                db.add(restaurant)
                restaurant_inserted += 1
            else:
                restaurant_updated += 1

            restaurant.name = item["name"]
            restaurant.city = item.get("city", "")
            restaurant.cuisine = item.get("cuisine", "")
            restaurant.rating = item.get("rating")
            restaurant.is_open = item.get("is_open", True)
            restaurant.description = item.get("description")

            restaurant.latitude = item.get("lat")
            restaurant.longitude = item.get("lng")
            restaurant.open_hours = item.get("open_hours")
            restaurant.price_band = item.get("price_band")

            restaurant.prep_time_minutes = item.get(
                "prep_time_minutes",
                item.get("prep_minutes")
            )

            db.flush()
            restaurant_map[source_id] = restaurant.id

        # Import dishes after restaurants
        for item in dishes_data:
            source_id = str(item["id"])
            restaurant_source_id = str(item["restaurant_id"])

            restaurant_db_id = restaurant_map.get(
                restaurant_source_id
            )

            if restaurant_db_id is None:
                skipped_dishes += 1
                continue

            dish = db.scalar(
                select(Dish).where(Dish.source_id == source_id)
            )

            if dish is None:
                dish = Dish(
                    source_id=source_id,
                    restaurant_id=restaurant_db_id,
                    name=item["name"],
                    price=float(item["price"]),
                )
                db.add(dish)
                dish_inserted += 1
            else:
                dish_updated += 1

            veg_type = str(
                item.get("veg_type", "nonveg")
            ).strip().lower()

            dish.restaurant_id = restaurant_db_id
            dish.name = item["name"]
            dish.description = item.get("description")
            dish.price = float(item["price"])

            dish.veg_type = veg_type or "nonveg"

            dish.is_veg = veg_type in {
                "veg", "vegetarian", "jain"
            }

            dish.is_available = item.get(
                "is_available", True
            )

            dish.jain_friendly = item.get(
                "jain_friendly", False
            )

            dish.spice_level = item.get("spice_level")

            dish.allergens = item.get(
                "allergens", []
            ) or []

            dish.prep_minutes = item.get(
                "prep_minutes"
            )

            dish.rating = item.get("rating")

        db.commit()

        print("\nDataset import completed successfully!")
        print("--------------------------------------")
        print(f"Restaurants inserted: {restaurant_inserted}")
        print(f"Restaurants updated:  {restaurant_updated}")
        print(f"Dishes inserted:      {dish_inserted}")
        print(f"Dishes updated:       {dish_updated}")
        print(f"Dishes skipped:       {skipped_dishes}")
        print("--------------------------------------")
        print(f"Total restaurants: {db.query(Restaurant).count()}")
        print(f"Total dishes:      {db.query(Dish).count()}")

    except Exception:
        db.rollback()
        raise

    finally:
        db.close()


if __name__ == "__main__":
    parser = argparse.ArgumentParser(
        description="Import Twiggy Genie dataset"
    )

    parser.add_argument(
        "--dataset-dir",
        type=Path,
        default=Path("dataset/twiggy_genie_v1")
    )

    args = parser.parse_args()

    import_dataset(args.dataset_dir)
