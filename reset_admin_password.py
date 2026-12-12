
from werkzeug.security import generate_password_hash
from database import get_connection
from getpass import getpass

print("===== Reset Admin Password =====")

username = input("Enter your admin username (Faiza): ").strip()

new_password = getpass("Enter your new password: ")
confirm_password = getpass("Confirm your new password: ")

if not username or not new_password:
    print("All fields are required.")
    raise SystemExit

if new_password != confirm_password:
    print("Passwords do not match.")
    raise SystemExit

if len(new_password) < 8:
    print("Password must be at least 8 characters.")
    raise SystemExit

password_hash = generate_password_hash(new_password)

connection = get_connection()

if connection is None:
    print("Database connection failed.")
    raise SystemExit

try:
    cursor = connection.cursor()

    cursor.execute("""
        UPDATE Admins
        SET PasswordHash = ?
        WHERE Username = ?
    """, (password_hash, username))

    if cursor.rowcount == 0:
        print("Admin username not found.")
    else:
        connection.commit()
        print("Admin password reset successfully!")

finally:
    connection.close()
