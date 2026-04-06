# LocalGems — Complete Setup & Run Guide

## What's Inside

```
localgems/
├── manage.py
├── requirements.txt
├── .env.example
├── schema.sql                  ← PostgreSQL schema (all 15 tables)
├── localgems/                  ← Django project config
│   ├── settings.py
│   ├── urls.py
│   └── wsgi.py
├── apps/
│   ├── users/                  ← Custom auth, dual role, avatar
│   ├── talent/                 ← Profiles, skills, portfolio, categories
│   ├── bookings/               ← Bookings, reviews, saved favorites
│   ├── payments/               ← Payment records
│   ├── messaging/              ← In-app chat
│   ├── notifications/          ← Alerts system
│   ├── events/                 ← Event requests
│   ├── reports/                ← Report/flag system
│   ├── spotlight/              ← Spotlight feature (₹2000/week, 6 slots)
│   └── adminpanel/             ← Admin dashboard + audit logs
├── templates/                  ← All HTML templates
└── static/
    ├── css/main.css            ← Blue theme, dark/light mode
    ├── css/extra.css           ← Dashboard, tables, talent detail
    └── js/main.js              ← Loader, auth cards, role switch, carousel
```

---

## Step 1 — Prerequisites

Make sure these are installed on your machine:

- **Python 3.11+** → https://python.org
- **PostgreSQL 15+** → https://postgresql.org
- **pip** (comes with Python)

Check versions:
```bash
python --version
psql --version
```

---

## Step 2 — Create the PostgreSQL Database

Open PostgreSQL shell:
```bash
psql -U postgres
```

Run these commands inside psql:
```sql
CREATE DATABASE localgems;
CREATE USER localgems_user WITH PASSWORD 'yourpassword';
GRANT ALL PRIVILEGES ON DATABASE localgems TO localgems_user;
\q
```

---

## Step 3 — Clone / Extract the Project

If you downloaded the ZIP, extract it:
```bash
unzip localgems_project.zip
cd localgems
```

---

## Step 4 — Create Python Virtual Environment

```bash
# Create venv
python -m venv venv

# Activate it
# On Windows:
venv\Scripts\activate

# On Mac/Linux:
source venv/bin/activate
```

---

## Step 5 — Install Dependencies

```bash
pip install -r requirements.txt
```

This installs:
- Django 5.0.4
- psycopg2-binary (PostgreSQL driver)
- Pillow (image handling)

---

## Step 6 — Configure Environment Variables

Copy the example env file:
```bash
cp .env.example .env
```

Open `.env` and fill in your values:
```env
SECRET_KEY=some-long-random-string-change-this
DEBUG=True
ALLOWED_HOSTS=localhost,127.0.0.1

DB_NAME=localgems
DB_USER=localgems_user
DB_PASSWORD=yourpassword
DB_HOST=localhost
DB_PORT=5432

# Optional — for spotlight approval email notifications
EMAIL_HOST=smtp.gmail.com
EMAIL_PORT=587
EMAIL_HOST_USER=yourapp@gmail.com
EMAIL_HOST_PASSWORD=your-gmail-app-password
```

Then tell Django to read from .env by adding these 3 lines at the TOP of `localgems/settings.py`:
```python
import environ
env = environ.Env()
environ.Env.read_env('.env')
```

And replace each hardcoded value with:
```python
SECRET_KEY = env('SECRET_KEY')
DEBUG      = env.bool('DEBUG', default=False)
# etc.
```

Or simply leave the settings.py as-is and edit the values directly inside settings.py (fine for local development).

---

## Step 7 — Run Database Migrations

```bash
python manage.py makemigrations users talent bookings payments messaging notifications events reports spotlight adminpanel
python manage.py migrate
```

---

## Step 8 — Load the PostgreSQL Schema (optional)

The `schema.sql` file contains the raw PostgreSQL DDL (all 15 tables, ENUMs, indexes, triggers). Django's migrations cover the same structure — you only need this file if you want to inspect the schema or set up a raw DB without migrations.

To run it manually:
```bash
psql -U localgems_user -d localgems -f schema.sql
```

---

## Step 9 — Create a Superuser (Admin account)

```bash
python manage.py createsuperuser
```

Enter your name, email, and password. Then open the DB and set role to Admin:
```bash
psql -U localgems_user -d localgems
UPDATE users SET role = 'Admin' WHERE email = 'your@email.com';
\q
```

---

## Step 10 — Add Avatar Images

Place 6 SVG or PNG avatar files in:
```
static/images/avatars/
    avatar_1.svg
    avatar_2.svg
    avatar_3.svg
    avatar_4.svg
    avatar_5.svg
    avatar_6.svg
```

You can use any free avatar set (e.g. https://multiavatar.com or DiceBear).

---

## Step 11 — Collect Static Files

```bash
python manage.py collectstatic
```

---

## Step 12 — Run the Development Server

```bash
python manage.py runserver
```

Open your browser at: **http://127.0.0.1:8000**

---

## How to Use the Platform

### As a New User
1. Go to http://127.0.0.1:8000
2. Click **Join Free** — the register card slides in on the homepage
3. Enter name, email or phone, pick an avatar, optionally tick "Register as Talentor"
4. Submit — you're logged in and redirected to your dashboard

### Role Switching
- In the navbar you'll see a **Client ↔ Talentor** toggle
- Click it → a confirmation popup appears → confirm → page reloads in the new role

### Spotlight Flow
1. Talentor goes to dashboard → clicks **Get Spotlight**
2. Fills in the request form → submitted to admin
3. Admin logs in → goes to **Admin Panel** → **Spotlight Requests** → clicks **Approve**
4. System sends email to talentor: "Approved! Pay ₹2000 to secure your slot"
5. Talentor pays → spotlight goes live on homepage carousel (max 6 per week)

### Category Request Flow
1. Talentor goes to their profile → request new category
2. Admin approves from Admin Panel → Category Requests
3. Category becomes available platform-wide

### Admin Panel
- Visit http://127.0.0.1:8000/admin-panel/
- Only accounts with `role = 'Admin'` can access it
- Manage: Spotlight requests, Category requests, Reports, Users, Audit logs

---

## Production Deployment Checklist

When going live, change these in `.env`:

```env
DEBUG=False
ALLOWED_HOSTS=yourdomain.com,www.yourdomain.com
SECRET_KEY=a-very-long-random-string-min-50-chars
```

And run with **gunicorn**:
```bash
pip install gunicorn
gunicorn localgems.wsgi:application --bind 0.0.0.0:8000 --workers 3
```

Use **Nginx** as reverse proxy and set up SSL with Let's Encrypt.

---

## Common Errors & Fixes

| Error | Fix |
|---|---|
| `django.db.utils.OperationalError: could not connect to server` | PostgreSQL is not running. Start it: `sudo service postgresql start` |
| `django.db.utils.ProgrammingError: relation "users" does not exist` | Run `python manage.py migrate` |
| `ModuleNotFoundError: No module named 'psycopg2'` | Run `pip install psycopg2-binary` |
| Static files not loading | Run `python manage.py collectstatic` |
| `CSRF verification failed` | Make sure you're not mixing HTTP and HTTPS in dev |

---

## File Summary — What Each File Does

| File | Purpose |
|---|---|
| `schema.sql` | Raw PostgreSQL schema — all 15 tables + ENUMs + triggers |
| `apps/users/models.py` | Custom User model — email/phone login, dual role, avatar (1-6) |
| `apps/users/backends.py` | Custom auth backend — login with email OR phone |
| `apps/users/views.py` | Register, login, logout, role switch, forgot/reset password |
| `apps/talent/models.py` | TalentProfile, TalentSkill, PortfolioMedia, CategoryRequest |
| `apps/spotlight/models.py` | SpotlightRequest, PromoSpotlight — 6 slots/week, ₹2000 fee |
| `apps/adminpanel/views.py` | Admin: approve/reject spotlights, categories, reports, ban users |
| `templates/home.html` | Homepage — spotlight carousel + all auth cards (no separate pages) |
| `static/css/main.css` | Full blue theme design system, dark/light mode, all components |
| `static/js/main.js` | Gem loader, auth card animations, role switch modal, carousel |
