
from sqlalchemy import inspect, text

from app.database import engine


def migrate_database():
    inspector = inspect(engine)

    if "users" not in inspector.get_table_names():
        print("Users table does not exist. Run the application first.")
        return

    columns = [
        column["name"]
        for column in inspector.get_columns("users")
    ]

    if "address" not in columns:
        with engine.begin() as connection:
            connection.execute(
                text(
                    "ALTER TABLE users "
                    "ADD COLUMN address VARCHAR(500) NOT NULL DEFAULT ''"
                )
            )

        print("Migration successful: address column added.")
    else:
        print("Migration skipped: address column already exists.")

    if "google_uid" not in columns:
        with engine.begin() as connection:
            connection.execute(
                text(
                    "ALTER TABLE users "
                    "ADD COLUMN google_uid VARCHAR(128)"
                )
            )

        print("Migration successful: google_uid column added.")
    else:
        print("Migration skipped: google_uid column already exists.")

    with engine.begin() as connection:
        connection.execute(
            text(
                "CREATE UNIQUE INDEX IF NOT EXISTS "
                "ix_users_google_uid ON users (google_uid)"
            )
        )

    print("Google UID unique index verified.")


if __name__ == "__main__":
    migrate_database()
