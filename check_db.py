
import sqlite3

db_path = "instance/autoconnect.db"

try:
    connection = sqlite3.connect(db_path)

    tables = connection.execute(
        "SELECT name FROM sqlite_master WHERE type = ?",
        ("table",)
    ).fetchall()

    print("\nAutoConnect Database Tables")
    print("---------------------------")

    for table in tables:
        print("✓", table[0])

    connection.close()

except sqlite3.Error as error:
    print("Database error:", error)
