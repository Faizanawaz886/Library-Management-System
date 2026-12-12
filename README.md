# Library Management System

A web-based Library Management System developed using Python Flask, HTML, CSS, JavaScript, and Microsoft SQL Server. It helps administrators manage books, members, categories, and book issuing and returning through a simple dashboard.

## Features

- **Admin Authentication:** Secure admin login, logout, and password management.
- **Dashboard:** Displays total books, members, issued books, available copies, and overdue books.
- **Book Management:** Add, view, edit, search, filter, and delete books.
- **Member Management:** Register, view, edit, search, and delete members.
- **Category Management:** Add, edit, view, and delete book categories.
- **Issue Books:** Issue available books to registered members with due dates.
- **Return Books:** Record book returns and update availability.
- **Admin Profile:** View administrator account information.
- **Database Integration:** Store and manage records using Microsoft SQL Server.

## Technologies Used

- Python
- Flask
- HTML5
- CSS3
- JavaScript
- Microsoft SQL Server
- SQL Server Management Studio (SSMS)
- Git and GitHub

## Project Structure

```text
Library_Management_System/
│
├── app.py
├── database.py
├── create_admin.py
├── reset_admin_password.py
├── .env
├── requirements.txt
│
├── templates/
│   ├── dashboard.html
│   ├── books.html
│   ├── add_book.html
│   ├── edit_book.html
│   ├── members.html
│   ├── add_member.html
│   ├── edit_member.html
│   ├── categories.html
│   ├── edit_category.html
│   ├── issue_book.html
│   ├── issued_books.html
│   ├── login.html
│   ├── admin_profile.html
│   └── change_password.html
│
├── static/
│   ├── style.css
│   └── script.js
│
└── venv/
```

## Installation and Setup

### 1. Clone the Repository

```bash
git clone YOUR_GITHUB_REPOSITORY_URL
cd Library_Management_System
```

### 2. Create a Virtual Environment

```bash
python -m venv venv
```

### 3. Activate the Virtual Environment

For Windows PowerShell:

```powershell
.\venv\Scripts\Activate.ps1
```

### 4. Install Dependencies

```bash
pip install -r requirements.txt
```

### 5. Configure the Database

- Install Microsoft SQL Server and SQL Server Management Studio.
- Start SQL Server LocalDB if using LocalDB.
- Create/configure the `LibraryManagementDB` database and required tables.
- Configure your database connection settings in the `.env` file.
- Make sure the required SQL Server ODBC driver is installed.

**Important:** Keep your actual database credentials and secret key private. Never upload your `.env` file to GitHub.

### 6. Run the Application

```bash
python app.py
```

Open your browser and visit:

```text
http://127.0.0.1:5000
```

## Purpose of the Project

The purpose of this project is to simplify library operations by providing a centralized system for managing books, members, and borrowing activities. It reduces manual record keeping and makes library management more organized and efficient.

## Screenshots

### Admin Dashboard
![Dashboard](screenshots/dashboard.png)

### Books Management
![Books Management](screenshots/books.png)

### Members Management
![Members Management](screenshots/members.png)

### Categories Management
![Categories Management](screenshots/categories.png)

### Issue Book
![Issue Book](screenshots/issue-book.png)

### Issued Books
![Issued Books](screenshots/issued-books.png)



