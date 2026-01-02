# TMF Marketplace Backend

Django REST Framework backend for TMF Marketplace - A stock photography platform.

## Setup Instructions

### 1. Install Dependencies

```bash
pip install -r requirements.txt
```

### 2. Environment Variables

Create a `.env` file in the root directory:

```env
HOST=localhost
PORT=5432
DATABASE=tmf
DB_USER=postgres
DB_PASSWORD=your_password

REGION=eu-north-1
AWS_ACCESS_KEY_ID=your_access_key
AWS_SECRET_ACCESS_KEY=your_secret_key
AWS_STORAGE_BUCKET_NAME=your_bucket_name

SECRET_KEY=your-secret-key-here
DEBUG=True
```

### 3. Database Setup

```bash
python manage.py makemigrations
python manage.py migrate
```

### 4. Create Superuser (Optional)

```bash
python manage.py createsuperuser
```

### 5. Run Server

```bash
python manage.py runserver
```

The API will be available at `http://localhost:8000`

## Tech Stack

- Python 3.8+
- Django 4.2.7
- Django REST Framework 3.14.0
- PostgreSQL
- AWS S3 (boto3)
- Pillow

## API Endpoints

- `POST /api/auth/register/` - Register new user
- `POST /api/auth/login/` - Login user
- `GET /api/auth/profile/` - Get current user profile
- `GET /api/photos/` - List photos
- `POST /api/photos/upload/` - Upload photo(s)
- `PATCH /api/photos/{id}/metadata/` - Update photo metadata
- `GET /api/photos/{id}/download/watermarked/` - Get watermarked download URL
- `GET /api/photos/{id}/download/hq/` - Get HQ download URL
