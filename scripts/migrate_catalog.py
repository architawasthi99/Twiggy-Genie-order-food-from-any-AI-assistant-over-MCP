
from sqlalchemy import inspect, text

from app.database import engine


NEW_COLUMNS = {
    "restaurants": {
        "latitude": "FLOAT",
        "longitude": "FLOAT",
        "open_hours": "VARCHAR(100)",
        "price_band": "INTEGER",
    },
    "dishes": {
        "veg_type": "VARCHAR(30) DEFAULT 'nonveg'",
        "jain_friendly": "BOOLEAN DEFAULT 0",
        "spice_level": "INTEGER",
        "allergens": "JSON",
        "prep_minutes": "INTEGER",
        "rating": "FLOAT",
    },
}


def migrate():
    with engine.begin() as connection:
        inspector = inspect(connection)

        for table_name, columns in NEW_COLUMNS.items():
            existing_columns = {
                column["name"]
                for column in inspector.get_columns(table_name)
            }

            for column_name, column_type in columns.items():
                if column_name not in existing_columns:
                    connection.execute(
                        text(
                            f"ALTER TABLE {table_name} "
                            f"ADD COLUMN {column_name} {column_type}"
                        )
                    )
                    print(f"Added: {table_name}.{column_name}")
                else:
                    print(f"Already exists: {table_name}.{column_name}")

    print("\nDatabase migration completed successfully!")


if __name__ == "__main__":
    migrate()
