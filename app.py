import os

from flask import (
    Flask, render_template, request,
    redirect, url_for, flash, session
)

from dotenv import load_dotenv
from werkzeug.security import check_password_hash, generate_password_hash
from database import get_connection

load_dotenv()

app = Flask(__name__)
app.secret_key = os.getenv("SECRET_KEY")

from functools import wraps

def login_required(view):
    @wraps(view)
    def wrapped_view(*args, **kwargs):
        if "admin_id" not in session:
            return redirect(url_for("login"))
        return view(*args, **kwargs)

    return wrapped_view

# ADMIN LOGIN

@app.route("/login", methods=["GET", "POST"])
def login():
    if request.method == "POST":
        username = request.form.get("username", "").strip()
        password = request.form.get("password", "")

        connection = get_connection()

        if connection is None:
            return "Database connection failed."

        try:
            cursor = connection.cursor()

            cursor.execute("""
                SELECT AdminID, PasswordHash, FullName
                FROM Admins
                WHERE Username = ?
            """, (username,))

            admin = cursor.fetchone()

        finally:
            connection.close()

        if admin and check_password_hash(admin.PasswordHash, password):
            session.clear()
            session["admin_id"] = admin.AdminID
            session["admin_name"] = admin.FullName

            return redirect(url_for("dashboard"))

        flash("Invalid username or password.")

    return render_template("login.html")


# DASHBOARD

@app.route("/")
@login_required
def dashboard():


    connection = get_connection()

    if connection is None:
        return "Database connection failed."

    try:
        cursor = connection.cursor()

        # Total Book Titles
        cursor.execute("SELECT COUNT(*) FROM Books")
        total_books = cursor.fetchone()[0]

        # Total Members
        cursor.execute("SELECT COUNT(*) FROM Members")
        total_members = cursor.fetchone()[0]

        # Currently Issued Books
        cursor.execute("""
            SELECT COUNT(*)
            FROM IssueRecords
            WHERE Status = 'Issued'
        """)
        issued_books = cursor.fetchone()[0]

        # Total Available Copies
        cursor.execute("""
            SELECT
                COALESCE(SUM(TotalCopies), 0) -
                (
                    SELECT COUNT(*)
                    FROM IssueRecords
                    WHERE Status = 'Issued'
                )
            FROM Books
        """)
        available_books = cursor.fetchone()[0]

        # Overdue Books
        cursor.execute("""
            SELECT COUNT(*)
            FROM IssueRecords
            WHERE Status = 'Issued'
              AND DueDate < CAST(GETDATE() AS DATE)
        """)
        overdue_books = cursor.fetchone()[0]

        return render_template(
            "dashboard.html",
            total_books=total_books,
            total_members=total_members,
            issued_books=issued_books,
            available_books=available_books,
            overdue_books=overdue_books
        )

    finally:
        connection.close()


# VIEW ALL BOOKS


# VIEW AND SEARCH BOOKS
@app.route("/books")
@login_required
def books():

    search = request.args.get("search", "").strip()
    selected_category = request.args.get("category", "").strip()

    connection = get_connection()

    if connection is None:
        return "Database connection failed."

    try:
        cursor = connection.cursor()

        # Get all categories for dropdown
        cursor.execute("""
            SELECT CategoryID, CategoryName
            FROM Categories
            ORDER BY CategoryName
        """)

        categories = cursor.fetchall()

        # Search and filter books
        query = """
            SELECT BookID, Title, Author, ISBN,
                   Category, TotalCopies, PublishedYear
            FROM Books
            WHERE (Title LIKE ?
               OR Author LIKE ?
               OR ISBN LIKE ?
               OR Category LIKE ?)
        """

        params = [
            f"%{search}%",
            f"%{search}%",
            f"%{search}%",
            f"%{search}%"
        ]

        # Apply category filter if selected
        if selected_category:
            query += " AND Category = ?"
            params.append(selected_category)

        query += " ORDER BY BookID"

        cursor.execute(query, params)

        all_books = cursor.fetchall()

        return render_template(
            "books.html",
            books=all_books,
            search=search,
            categories=categories,
            selected_category=selected_category
        )

    finally:
        connection.close()


# ADD NEW BOOK
@app.route("/add-book", methods=["GET", "POST"])
@login_required
def add_book():

    connection = get_connection()

    if connection is None:
        return "Database connection failed."

    try:
        cursor = connection.cursor()

        cursor.execute("""
            SELECT CategoryID, CategoryName
            FROM Categories
            ORDER BY CategoryName
        """)

        categories = cursor.fetchall()

        if request.method == "POST":

            title = request.form.get("title", "").strip()
            author = request.form.get("author", "").strip()
            isbn = request.form.get("isbn", "").strip()
            category = request.form.get("category", "").strip()
            copies = request.form.get("copies", "1")
            year = request.form.get("year", "").strip()

            if not title or not author or not category:
                return render_template(
                    "add_book.html",
                    categories=categories,
                    message="Title, author and category are required."
                )

            cursor.execute("""
                SELECT COUNT(*)
                FROM Categories
                WHERE CategoryName = ?
            """, (category,))

            if cursor.fetchone()[0] == 0:
                return render_template(
                    "add_book.html",
                    categories=categories,
                    message="Please select a valid category."
                )

            try:
                copies = int(copies)
                year = int(year) if year else None

                if copies < 0 or (year is not None and year < 1):
                    raise ValueError

            except ValueError:
                return render_template(
                    "add_book.html",
                    categories=categories,
                    message="Please enter valid copies and year."
                )

            cursor.execute("""
                INSERT INTO Books
                (Title, Author, ISBN, Category, TotalCopies, PublishedYear)
                VALUES (?, ?, ?, ?, ?, ?)
            """, (title, author, isbn, category, copies, year))

            connection.commit()

            flash("Book added successfully!")
            return redirect(url_for("books"))

        return render_template(
            "add_book.html",
            categories=categories
        )

    except Exception as error:
        connection.rollback()
        return f"Error saving book: {error}"

    finally:
        connection.close()



# EDIT BOOK

# EDIT BOOK
@app.route("/edit-book/<int:book_id>", methods=["GET", "POST"])
@login_required
def edit_book(book_id):

    connection = get_connection()

    if connection is None:
        return "Database connection failed."

    try:
        cursor = connection.cursor()

        # Load categories from SQL Server
        cursor.execute("""
            SELECT CategoryID, CategoryName
            FROM Categories
            ORDER BY CategoryName
        """)

        categories = cursor.fetchall()

        cursor.execute("""
            SELECT BookID, Title, Author, ISBN,
                   Category, TotalCopies, PublishedYear
            FROM Books
            WHERE BookID = ?
        """, (book_id,))

        book = cursor.fetchone()

        if book is None:
            return "Book not found.", 404

        if request.method == "POST":

            title = request.form.get("title", "").strip()
            author = request.form.get("author", "").strip()
            isbn = request.form.get("isbn", "").strip()
            category = request.form.get("category", "").strip()
            copies = request.form.get("copies", "")
            year = request.form.get("year", "").strip()

            try:
                copies = int(copies)
                year = int(year) if year else None

                if not title or not author or not category:
                    raise ValueError

                if copies < 0 or (year is not None and year < 1):
                    raise ValueError

            except ValueError:
                return render_template(
                    "edit_book.html",
                    book=book,
                    categories=categories,
                    message="Please enter valid book details."
                )

            # Validate selected category
            cursor.execute("""
                SELECT COUNT(*)
                FROM Categories
                WHERE CategoryName = ?
            """, (category,))

            if cursor.fetchone()[0] == 0:
                return render_template(
                    "edit_book.html",
                    book=book,
                    categories=categories,
                    message="Please select a valid category."
                )

            # Check currently issued copies
            cursor.execute("""
                SELECT COUNT(*)
                FROM IssueRecords
                WHERE BookID = ? AND Status = 'Issued'
            """, (book_id,))

            issued_count = cursor.fetchone()[0]

            if copies < issued_count:
                return render_template(
                    "edit_book.html",
                    book=book,
                    categories=categories,
                    message=f"Cannot set copies below {issued_count}. "
                            "Some copies are currently issued."
                )

            cursor.execute("""
                UPDATE Books
                SET Title = ?,
                    Author = ?,
                    ISBN = ?,
                    Category = ?,
                    TotalCopies = ?,
                    PublishedYear = ?
                WHERE BookID = ?
            """, (
                title, author, isbn, category,
                copies, year, book_id
            ))

            connection.commit()

            flash("Book updated successfully!")
            return redirect(url_for("books"))

        return render_template(
            "edit_book.html",
            book=book,
            categories=categories
        )

    except Exception as error:
        connection.rollback()
        return f"Error updating book: {error}"

    finally:
        connection.close()


# DELETE BOOK
@app.route("/delete-book/<int:book_id>", methods=["POST"])
@login_required
def delete_book(book_id):

    connection = get_connection()

    if connection is None:
        return "Database connection failed."

    try:
        cursor = connection.cursor()

        # Check whether this book has issue records
        cursor.execute("""
            SELECT COUNT(*)
            FROM IssueRecords
            WHERE BookID = ?
        """, (book_id,))

        issue_count = cursor.fetchone()[0]

        if issue_count > 0:
            return (
                "This book cannot be deleted because it has "
                "issue history. You can keep the record instead."
            ), 400

        cursor.execute("""
            DELETE FROM Books
            WHERE BookID = ?
        """, (book_id,))

        if cursor.rowcount == 0:
            connection.rollback()
            return "Book not found.", 404

        connection.commit()

        return redirect(url_for("books"))

    except Exception as error:
        connection.rollback()
        return f"Error deleting book: {error}"

    finally:
        connection.close()
        
# =========================
# MEMBER MANAGEMENT
# =========================

@app.route("/members")
@login_required
def members():
    search = request.args.get("search", "").strip()

    connection = get_connection()
    if connection is None:
        return "Database connection failed."

    try:
        cursor = connection.cursor()

        cursor.execute("""
            SELECT MemberID, FullName, Email, Phone,
                   Department, RegistrationDate
            FROM Members
            WHERE FullName LIKE ?
               OR Email LIKE ?
               OR Phone LIKE ?
               OR Department LIKE ?
            ORDER BY MemberID
        """, (
            f"%{search}%",
            f"%{search}%",
            f"%{search}%",
            f"%{search}%"
        ))

        all_members = cursor.fetchall()

        return render_template(
            "members.html",
            members=all_members,
            search=search
        )

    finally:
        connection.close()

@app.route("/add-member", methods=["GET", "POST"])
@login_required
def add_member():

    if request.method == "POST":
        name = request.form.get("name", "").strip()
        email = request.form.get("email", "").strip()
        phone = request.form.get("phone", "").strip()
        department = request.form.get("department", "").strip()

        if not name:
            return "Member name is required."

        connection = get_connection()
        if connection is None:
            return "Database connection failed."

        try:
            cursor = connection.cursor()

            cursor.execute("""
                INSERT INTO Members
                (FullName, Email, Phone, Department)
                VALUES (?, ?, ?, ?)
            """, (name, email, phone, department))

            connection.commit()

        finally:
            connection.close()

        return redirect(url_for("members"))

    return render_template("add_member.html")


@app.route("/edit-member/<int:member_id>", methods=["GET", "POST"])
@login_required
def edit_member(member_id):
    connection = get_connection()
    if connection is None:
        return "Database connection failed."

    try:
        cursor = connection.cursor()

        if request.method == "POST":
            name = request.form.get("name", "").strip()
            email = request.form.get("email", "").strip()
            phone = request.form.get("phone", "").strip()
            department = request.form.get("department", "").strip()

            if not name:
                return "Member name is required."

            cursor.execute("""
                UPDATE Members
                SET FullName = ?, Email = ?, Phone = ?, Department = ?
                WHERE MemberID = ?
            """, (name, email, phone, department, member_id))

            connection.commit()
            return redirect(url_for("members"))

        cursor.execute("""
            SELECT MemberID, FullName, Email, Phone, Department
            FROM Members
            WHERE MemberID = ?
        """, (member_id,))

        member = cursor.fetchone()

        if member is None:
            return "Member not found."

        return render_template("edit_member.html", member=member)

    finally:
        connection.close()


@app.route("/delete-member/<int:member_id>", methods=["POST"])
@login_required
def delete_member(member_id):
    connection = get_connection()
    if connection is None:
        return "Database connection failed."

    try:
        cursor = connection.cursor()

        cursor.execute("""
            SELECT COUNT(*)
            FROM IssueRecords
            WHERE MemberID = ?
        """, (member_id,))

        issue_count = cursor.fetchone()[0]

        if issue_count > 0:
            return "This member cannot be deleted because they have issue history."

        cursor.execute("""
            DELETE FROM Members
            WHERE MemberID = ?
        """, (member_id,))

        connection.commit()

    finally:
        connection.close()

    return redirect(url_for("members"))


# =========================
# BOOK ISSUE MANAGEMENT
# =========================

@app.route("/issue-book", methods=["GET", "POST"])
@login_required
def issue_book():
    connection = get_connection()

    if connection is None:
        return "Database connection failed."

    try:
        cursor = connection.cursor()

        if request.method == "POST":
            book_id = request.form.get("book_id")
            member_id = request.form.get("member_id")
            due_date = request.form.get("due_date")

            if not book_id or not member_id or not due_date:
                return "Please fill in all fields."

            cursor.execute("""
                SELECT TotalCopies
                FROM Books
                WHERE BookID = ?
            """, (book_id,))

            book = cursor.fetchone()

            if book is None:
                return "Book not found."

            cursor.execute("""
                SELECT COUNT(*)
                FROM IssueRecords
                WHERE BookID = ? AND Status = 'Issued'
            """, (book_id,))

            issued_count = cursor.fetchone()[0]

            if issued_count >= book.TotalCopies:
                return "Sorry! No copies of this book are available."

            cursor.execute("""
                SELECT MemberID
                FROM Members
                WHERE MemberID = ?
            """, (member_id,))

            member = cursor.fetchone()

            if member is None:
                return "Member not found."

            cursor.execute("""
                INSERT INTO IssueRecords
                (BookID, MemberID, DueDate, Status)
                VALUES (?, ?, ?, 'Issued')
            """, (book_id, member_id, due_date))

            connection.commit()

            return redirect(url_for("issued_books"))

        cursor.execute("""
            SELECT BookID, Title, TotalCopies
            FROM Books
            ORDER BY Title
        """)
        books = cursor.fetchall()

        cursor.execute("""
            SELECT MemberID, FullName
            FROM Members
            ORDER BY FullName
        """)
        members = cursor.fetchall()

        return render_template(
            "issue_book.html",
            books=books,
            members=members
        )

    finally:
        connection.close()


@app.route("/issued-books")
@login_required
def issued_books():
    connection = get_connection()

    if connection is None:
        return "Database connection failed."

    try:
        cursor = connection.cursor()

        cursor.execute("""
            SELECT
                I.IssueID,
                B.Title,
                M.FullName,
                I.IssueDate,
                I.DueDate,
                I.Status
            FROM IssueRecords I
            INNER JOIN Books B ON I.BookID = B.BookID
            INNER JOIN Members M ON I.MemberID = M.MemberID
            ORDER BY I.IssueID DESC
        """)

        records = cursor.fetchall()

        return render_template(
            "issued_books.html",
            records=records
        )

    finally:
        connection.close()
        
# =========================
# BOOK RETURN MANAGEMENT
# =========================

@app.route("/return-book/<int:issue_id>", methods=["POST"])
@login_required
def return_book(issue_id):
    connection = get_connection()

    if connection is None:
        return "Database connection failed."

    try:
        cursor = connection.cursor()

        cursor.execute("""
            SELECT Status
            FROM IssueRecords
            WHERE IssueID = ?
        """, (issue_id,))

        issue = cursor.fetchone()

        if issue is None:
            return "Issue record not found."

        if issue.Status == "Returned":
            return "This book has already been returned."

        cursor.execute("""
            UPDATE IssueRecords
            SET Status = 'Returned'
            WHERE IssueID = ?
        """, (issue_id,))

        cursor.execute("""
            INSERT INTO ReturnRecords (IssueID, ReturnDate, Remarks)
            VALUES (?, GETDATE(), ?)
        """, (issue_id, "Book returned successfully"))

        connection.commit()

        return redirect(url_for("issued_books"))

    finally:
        connection.close()
# ADMIN LOGOUT
# CHANGE ADMIN PASSWORD

@app.route("/change-password", methods=["GET", "POST"])
@login_required
def change_password():

    if request.method == "POST":

        current_password = request.form.get("current_password")
        new_password = request.form.get("new_password")
        confirm_password = request.form.get("confirm_password")

        if new_password != confirm_password:
            flash("New passwords do not match.")
            return redirect(url_for("change_password"))

        if len(new_password) < 8:
            flash("New password must be at least 8 characters.")
            return redirect(url_for("change_password"))

        connection = get_connection()

        if connection is None:
            return "Database connection failed."

        try:
            cursor = connection.cursor()

            cursor.execute("""
                SELECT PasswordHash
                FROM Admins
                WHERE AdminID = ?
            """, (session["admin_id"],))

            admin = cursor.fetchone()

            if admin is None:
                session.clear()
                return redirect(url_for("login"))

            if not check_password_hash(admin.PasswordHash, current_password):
                flash("Current password is incorrect.")
                return redirect(url_for("change_password"))

            new_password_hash = generate_password_hash(new_password)

            cursor.execute("""
                UPDATE Admins
                SET PasswordHash = ?
                WHERE AdminID = ?
            """, (new_password_hash, session["admin_id"]))

            connection.commit()

            flash("Password updated successfully!")

            return redirect(url_for("admin_profile"))

        finally:
            connection.close()

    return render_template("change_password.html")
# VIEW CATEGORIES

@app.route("/categories")
@login_required
def categories():

    connection = get_connection()

    if connection is None:
        return "Database connection failed."

    try:
        cursor = connection.cursor()

        cursor.execute("""
            SELECT CategoryID, CategoryName
            FROM Categories
            ORDER BY CategoryName
        """)

        categories = cursor.fetchall()

        return render_template(
            "categories.html",
            categories=categories
        )

    finally:
        connection.close()


# ADD CATEGORY

@app.route("/add-category", methods=["POST"])
@login_required
def add_category():

    category_name = request.form.get("category_name", "").strip()

    if not category_name:
        flash("Category name is required.")
        return redirect(url_for("categories"))

    connection = get_connection()

    if connection is None:
        return "Database connection failed."

    try:
        cursor = connection.cursor()

        cursor.execute("""
            SELECT COUNT(*)
            FROM Categories
            WHERE CategoryName = ?
        """, (category_name,))

        if cursor.fetchone()[0] > 0:
            flash("This category already exists.")
        else:
            cursor.execute("""
                INSERT INTO Categories (CategoryName)
                VALUES (?)
            """, (category_name,))

            connection.commit()
            flash("Category added successfully!")

        return redirect(url_for("categories"))

    finally:
        connection.close()
        # EDIT CATEGORY

@app.route("/edit-category/<int:category_id>", methods=["GET", "POST"])
@login_required
def edit_category(category_id):

    connection = get_connection()

    if connection is None:
        return "Database connection failed."

    try:
        cursor = connection.cursor()

        if request.method == "POST":

            category_name = request.form.get(
                "category_name", ""
            ).strip()

            if not category_name:
                flash("Category name is required.")
                return redirect(
                    url_for("edit_category", category_id=category_id)
                )

            cursor.execute("""
                SELECT COUNT(*)
                FROM Categories
                WHERE CategoryName = ?
                  AND CategoryID != ?
            """, (category_name, category_id))

            if cursor.fetchone()[0] > 0:
                flash("This category already exists.")
                return redirect(
                    url_for("edit_category", category_id=category_id)
                )

            cursor.execute("""
                UPDATE Categories
                SET CategoryName = ?
                WHERE CategoryID = ?
            """, (category_name, category_id))

            connection.commit()

            flash("Category updated successfully!")
            return redirect(url_for("categories"))

        cursor.execute("""
            SELECT CategoryID, CategoryName
            FROM Categories
            WHERE CategoryID = ?
        """, (category_id,))

        category = cursor.fetchone()

        if category is None:
            return "Category not found.", 404

        return render_template(
            "edit_category.html",
            category=category
        )

    finally:
        connection.close()
        # DELETE CATEGORY

@app.route("/delete-category/<int:category_id>", methods=["POST"])
@login_required
def delete_category(category_id):

    connection = get_connection()

    if connection is None:
        return "Database connection failed."

    try:
        cursor = connection.cursor()

        cursor.execute("""
            SELECT CategoryName
            FROM Categories
            WHERE CategoryID = ?
        """, (category_id,))

        category = cursor.fetchone()

        if category is None:
            flash("Category not found.")
            return redirect(url_for("categories"))

        cursor.execute("""
            SELECT COUNT(*)
            FROM Books
            WHERE Category = ?
        """, (category.CategoryName,))

        if cursor.fetchone()[0] > 0:
            flash("Cannot delete this category because books are using it.")
        else:
            cursor.execute("""
                DELETE FROM Categories
                WHERE CategoryID = ?
            """, (category_id,))

            connection.commit()
            flash("Category deleted successfully!")

        return redirect(url_for("categories"))

    finally:
        connection.close()
        
# ADMIN PROFILE


@app.route("/admin-profile")
@login_required
def admin_profile():
    connection = get_connection()

    if connection is None:
        return "Database connection failed."

    try:
        cursor = connection.cursor()

        cursor.execute("""
            SELECT FullName, Username, CreatedAt
            FROM Admins
            WHERE AdminID = ?
        """, (session["admin_id"],))

        admin = cursor.fetchone()

        if admin is None:
            session.clear()
            return redirect(url_for("login"))

        return render_template(
            "admin_profile.html",
            admin=admin
        )

    finally:
        connection.close()

@app.route("/logout")
def logout():
    session.clear()
    flash("You have been logged out.")
    return redirect(url_for("login"))


if __name__ == "__main__":
    app.run(debug=True)
