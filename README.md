# News Portal

Django news application with role-based access control.

## Setup

1. Install dependencies:
```bash
pip install -r requirements.txt
```

2. Run migrations:
```bash
python manage.py makemigrations
python manage.py migrate
```

3. Set up groups:
```bash
python manage.py setup_groups
```

4. Create superuser:
```bash
python manage.py createsuperuser
```

5. Run server:
```bash
python manage.py runserver
```

## Features

- Custom User model with three roles: Reader, Editor, Journalist
- Article management with approval workflow
- Publisher and journalist subscriptions
- Email notifications when articles are approved
- Twitter/X integration for posting approved articles
- RESTful API with authentication

## User Roles

- **Reader**: View articles and subscribe to publishers/journalists
- **Journalist**: Create and edit articles
- **Editor**: Approve/reject articles

## API

The API uses token authentication. Get your token from `/api/token/` endpoint.

Endpoints:
- `/api/articles/subscribed/` - Get subscribed articles
- `/api/articles/publisher/{id}/` - Get publisher articles
- `/api/articles/journalist/{id}/` - Get journalist articles
- `/api/publishers/` - List all publishers

## Testing

Run tests:
```bash
python manage.py test
```

## Database

The project uses SQLite by default. To use MariaDB, configure it in settings.py and set `USE_SQLITE=False` in your environment.
