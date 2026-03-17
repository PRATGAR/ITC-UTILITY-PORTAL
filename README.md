# ITC Utility Portal

Preventive maintenance checklist management system built with Django.

Project: Software Engineering (DLMCSPSE01) — IU Internationale Hochschule

## Features

- 4 asset categories: Electrical, HVAC, Plumbing, Fire Safety
- Role-based access (Admin / Technician)
- Digital checklist creation, submission and review
- Excel export of submission data
- Analytics dashboard with pass/fail tracking
- Docker deployment, AWS Elastic Beanstalk support

## Quick Start

```bash
pip install -r requirements.txt
python manage.py migrate
python manage.py seed_data
python manage.py runserver
```

Open http://127.0.0.1:8000

**Demo logins:**
- Admin: `admin` / `admin123`
- Technician: `tech1` / `tech123`

## Docker

```bash
docker-compose up --build
```

## AWS Deployment

1. Install EB CLI: `pip install awsebcli`
2. `eb init -p docker itc-utility-portal`
3. `eb create itc-portal-env`
4. `eb setenv DJANGO_SECRET_KEY=<secret> DJANGO_DEBUG=False ALLOWED_HOSTS=<eb-url>`
5. `eb deploy`

## Tests

```bash
python manage.py test maintenance
```

## Tech Stack

| Layer | Technology |
|---|---|
| Backend | Django 5.2 |
| Frontend | Bootstrap 5.3 |
| Database | SQLite (dev) / PostgreSQL (prod) |
| Export | openpyxl |
| Static | WhiteNoise |
| Server | Gunicorn |
| Deploy | Docker, AWS EB |
