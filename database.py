
import sqlite3
from pathlib import Path
from werkzeug.security import generate_password_hash

from config import Config


def get_db():
    """Create and return a database connection."""

    db_path = Path(Config.DATABASE)
    db_path.parent.mkdir(parents=True, exist_ok=True)

    connection = sqlite3.connect(db_path)
    connection.row_factory = sqlite3.Row
    connection.execute("PRAGMA foreign_keys = ON")

    return connection


def init_db():
    """Initialize AutoConnect database tables."""

    connection = get_db()
    cursor = connection.cursor()

    # 1. USERS TABLE
    cursor.execute("""
        CREATE TABLE IF NOT EXISTS users (
            user_id INTEGER PRIMARY KEY AUTOINCREMENT,
            username TEXT NOT NULL,
            email TEXT NOT NULL UNIQUE,
            password_hash TEXT NOT NULL,
            role TEXT NOT NULL DEFAULT 'user'
                CHECK(role IN ('user', 'admin')),
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
        )
    """)

    # 2. LOCATIONS TABLE
    cursor.execute("""
        CREATE TABLE IF NOT EXISTS locations (
            location_id INTEGER PRIMARY KEY AUTOINCREMENT,
            location_name TEXT NOT NULL COLLATE NOCASE UNIQUE,
            district TEXT NOT NULL
        )
    """)

    # 3. DRIVERS TABLE
    cursor.execute("""
        CREATE TABLE IF NOT EXISTS drivers (
            driver_id INTEGER PRIMARY KEY AUTOINCREMENT,
            driver_name TEXT NOT NULL,
            phone_number TEXT NOT NULL,
            vehicle_type TEXT NOT NULL DEFAULT 'Auto Rickshaw',
            location_id INTEGER NOT NULL,
            submitted_by INTEGER NOT NULL,
            status TEXT NOT NULL DEFAULT 'pending'
                CHECK(status IN ('pending', 'approved', 'rejected')),
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,

            FOREIGN KEY(location_id)
                REFERENCES locations(location_id),

            FOREIGN KEY(submitted_by)
                REFERENCES users(user_id)
        )
    """)

    # 4. REVIEWS TABLE
    cursor.execute("""
        CREATE TABLE IF NOT EXISTS reviews (
            review_id INTEGER PRIMARY KEY AUTOINCREMENT,
            driver_id INTEGER NOT NULL,
            user_id INTEGER NOT NULL,
            rating INTEGER NOT NULL CHECK(rating BETWEEN 1 AND 5),
            review_text TEXT NOT NULL,
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,

            FOREIGN KEY(driver_id)
                REFERENCES drivers(driver_id) ON DELETE CASCADE,

            FOREIGN KEY(user_id)
                REFERENCES users(user_id) ON DELETE CASCADE,

            UNIQUE(driver_id, user_id)
        )
    """)

    # Indexes for faster location search
    cursor.execute("""
        CREATE INDEX IF NOT EXISTS idx_drivers_location
        ON drivers(location_id, status)
    """)

    cursor.execute("""
        CREATE INDEX IF NOT EXISTS idx_reviews_driver
        ON reviews(driver_id)
    """)

    # Create initial administrator account
    admin_email = "admin@autoconnect.local"

    existing_admin = cursor.execute(
        "SELECT user_id FROM users WHERE email = ?",
        (admin_email,)
    ).fetchone()

    if not existing_admin:
        cursor.execute("""
            INSERT INTO users (
                username, email, password_hash, role
            )
            VALUES (?, ?, ?, ?)
        """, (
            "AutoConnect Admin",
            admin_email,
            generate_password_hash("Admin@12345"),
            "admin"
        ))

    admin = cursor.execute(
        "SELECT user_id FROM users WHERE email = ?",
        (admin_email,)
    ).fetchone()

    admin_id = admin["user_id"]

    # Insert sample locations
    sample_locations = [
        ("Sreekrishnapuram", "Palakkad"),
        ("Mannarkkad", "Palakkad"),
        ("Ottapalam", "Palakkad"),
        ("Palakkad", "Palakkad"),
        ("Shoranur", "Palakkad"),
        ("Cherpulassery", "Palakkad")
    ]

    cursor.executemany("""
        INSERT OR IGNORE INTO locations (
            location_name, district
        )
        VALUES (?, ?)
    """, sample_locations)

    # Insert fictional sample drivers
    sample_drivers = [
        ("Demo Driver One", "0000000001", "Sreekrishnapuram"),
        ("Demo Driver Two", "0000000002", "Mannarkkad"),
        ("Demo Driver Three", "0000000003", "Ottapalam"),
        ("Demo Driver Four", "0000000004", "Palakkad"),
        ("Demo Driver Five", "0000000005", "Shoranur"),
        ("Demo Driver Six", "0000000006", "Cherpulassery")
    ]

    for name, phone, area in sample_drivers:

        location = cursor.execute("""
            SELECT location_id
            FROM locations
            WHERE location_name = ?
        """, (area,)).fetchone()

        existing_driver = cursor.execute("""
            SELECT driver_id
            FROM drivers
            WHERE phone_number = ?
        """, (phone,)).fetchone()

        if location and not existing_driver:
            cursor.execute("""
                INSERT INTO drivers (
                    driver_name,
                    phone_number,
                    vehicle_type,
                    location_id,
                    submitted_by,
                    status
                )
                VALUES (?, ?, ?, ?, ?, ?)
            """, (
                name,
                phone,
                "Auto Rickshaw",
                location["location_id"],
                admin_id,
                "approved"
            ))

    connection.commit()
    connection.close()

    print("AutoConnect database initialized successfully!")
    print("Users, Locations, Drivers and Reviews tables are ready.")
    print("Fictional sample driver records inserted.")


if __name__ == "__main__":
    init_db()
