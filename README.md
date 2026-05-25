# Four Temperaments Quiz Pro

A Flask web app for a 40-question temperament quiz covering Choleric, Sanguine, Melancholic, and Phlegmatic personality types.

## Features

- 40-question quiz
- Name and optional email capture
- Automatic scoring and dominant/blended temperament result
- SQLite database storage
- Shareable result links
- PDF result download
- Chart.js score chart
- Admin login and dashboard
- Render-ready deployment files

## Local Setup

```bash
python -m venv venv
```

Windows PowerShell:

```bash
venv\Scripts\Activate
```

Install dependencies:

```bash
pip install -r requirements.txt
```

Run locally:

```bash
python app.py
```

Open:

```text
http://127.0.0.1:5000
```

## Admin Dashboard

Admin URL:

```text
http://127.0.0.1:5000/admin
```

Default local password:

```text
admin123
```

Before deploying publicly, set a secure environment variable:

```text
ADMIN_PASSWORD=your-secure-password
SECRET_KEY=your-random-secret-key
```

## Deploy on Render

Build command:

```bash
pip install -r requirements.txt
```

Start command:

```bash
gunicorn app:app
```

## Important Note

This quiz is for personal reflection and is not a clinical psychological assessment.
