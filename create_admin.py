
from getpass import getpass
from werkzeug.security import generate_password_hash
from database import get_connection

print("===== Create Admin Account =====")

username = input("Enter admin username: ").strip()
full_name = input("Enter admin full name: ").strip()
password = getpass("Enter admin password: ")
confirm_password = getpass("Confirm admin password: ")

if not username or not full_name or not password:
    print("All fields are required.")
    raise SystemExit

if password != confirm_password:
    print("Passwords do not match.")
    raise SystemExit

password_hash = generate_password_hash(password)

connection = get_connection()

if connection is None:
    print("Database connection failed.")
    raise SystemExit

try:
    cursor = connection.cursor()

    cursor.execute(
        "SELECT COUNT(*) FROM Admins WHERE Username = ?",
        (username,)
    )

    if cursor.fetchone()[0] > 0:
        print("This username already exists.")
    else:
        cursor.execute("""
            INSERT INTO Admins (Username, PasswordHash, FullName)
            VALUES (?, ?, ?)
        """, (username, password_hash, full_name))

        connection.commit()
        print("Admin account created successfully!")

finally:
    connection.close()
