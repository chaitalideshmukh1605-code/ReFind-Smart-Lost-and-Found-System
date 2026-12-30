# ReFind – Smart Student Lost and Found System

A beginner-friendly Flask + SQLite college lost-and-found website.

## Features
- Student registration and login (passwords are hashed)
- Dashboard with open/lost/found report counts
- Submit lost and found reports
- Browse and search open reports
- View item details and reporter contact information
- View your own reports and mark them Open or Resolved
- Update profile name
- Optional item image upload (PNG, JPG, JPEG, GIF, WEBP; max 5 MB)

## Requirements
- Python 3.10 or newer
- VS Code (recommended)

## Setup (Windows)
1. Extract this ZIP.
2. Open the `ReFind_Smart_Student_Lost_and_Found_System` folder in VS Code.
3. Open Terminal > New Terminal.
4. Create a virtual environment:
   ```bash
   python -m venv venv
   ```
5. Activate it:
   ```bash
   venv\Scripts\activate
   ```
   If PowerShell blocks activation, use Command Prompt terminal and run the same activation command.
6. Install dependencies:
   ```bash
   python -m pip install -r requirements.txt
   ```
7. Run the app:
   ```bash
   python app.py
   ```
8. Open http://127.0.0.1:5000 in your browser.
9. Register a student account and log in.

The SQLite database (`refind.db`) is created automatically the first time the app starts.

## Project structure
- `app.py` – Flask routes, validation, authentication, database operations
- `templates/` – HTML pages
- `static/css/style.css` – website styling
- `static/uploads/` – uploaded item photos
- `requirements.txt` – Python dependencies

## Important before deployment
- Set a strong random `SECRET_KEY` environment variable.
- Turn off Flask debug mode (`debug=False`).
- Use HTTPS and review upload/security settings.
- This is an educational starter project, not a production-ready public service.
