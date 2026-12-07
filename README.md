<<<<<<< HEAD
CS456-Group-project-2

## Team Members
Ryan Amisi, Davis Agnigbakou

## Project Description
Secure task manager implements role based access control, server side session mangement, and authentication 

This web application is built for CS456 Modern Cybersecurity mini group project 

## Tech
- Python 3
- Flask
- Flask-WTF
- SQLite
- HTML and CSS

## Requirments
- Python 3.9 or newer
- pip

## Installation

### 1. Clone the repository

```bash
git clone github repo URL 
cd secure-task-manager
```

### 2. Create a virtual environment

macOS/Linux:

```bash
python3 -m venv .venv
source .venv/bin/activate
```

Windows PowerShell:

```powershell
py -3 -m venv .venv
.venv\Scripts\Activate.ps1
```

### 3. Install dependencies

```bash
pip install -r requirements.txt
```

### 4. Initialize the database

```bash
python database.py
```

The application also initializes the database
automatically when started.

### 5. Start the application

```bash
python app.py
```

### 6. Open the application

http://localhost:5000

## Demonstration Accounts

| Username | Password | Role |
|---|---|---|
| user1 | User123! | Standard User |
| user2 | User123! | Standard User |
| admin | Admin123! | Administrator |

These credentials are for local demonstration only.

## Security Features

1. Password hashing using PBKDF2-SHA256.
2. High-entropy random session identifiers.
3. Server-side session storage in SQLite.
4. SHA-256 hashing of stored session tokens.
5. Session expiration after one hour.
6. Session invalidation upon logout.
7. HttpOnly and SameSite cookie settings.
8. CSRF protection on POST forms.
9. User-specific task ownership enforcement.
10. Administrator role authorization.

## User Functionality

Standard users can:

- Log in and log out.
- Create tasks.
- View their own tasks.
- Mark their tasks as completed.
- Delete their own tasks.

## Administrator Functionality

Administrators can:

- Access the administrator dashboard.
- View tasks belonging to all users.
- Delete tasks belonging to any user.

## Local Development Security Note

The application uses HTTP for local development.
The Secure cookie flag is disabled for localhost.

Before deployment, configure HTTPS, enable secure cookies,
set a strong SECRET_KEY environment variable, and disable
Flask debug mode.

## Database

SQLite database location:

instance/tasks.db

The database is created automatically.
The database file is excluded from GitHub.
=======
# CS456-Group-project-2
>>>>>>> 0aa61ad4b1996bf5175eece2c948205fccb8b7e7
