# Campus Placement Management System

A simple web-based application for managing student placements, company job listings, and application tracking.

## Technologies

- Frontend: HTML, CSS, JavaScript
- Backend: Python, Flask
- Database: MySQL

## Setup

1. Install dependencies:
   ```bash
   python -m pip install -r requirements.txt
   ```

2. Create the database and tables using `schema.sql`.

3. Update database connection settings in `app.py`:
   ```python
   DB_CONFIG = {
       "host": "localhost",
       "user": "root",
       "password": "password",
       "database": "campus_placement"
   }
   ```

4. Run the application:
   ```bash
   python app.py
   ```

5. Open `http://127.0.0.1:5000` in your browser.

## Features

- Student registration and login
- Company registration and login
- Students can upload resumes and apply to jobs
- Companies can post jobs and view applications
- Application status tracking

## Notes

- Passwords are stored in plain text in this demo implementation. Use hashing for production.
- The resume upload folder is `static/resumes`.
