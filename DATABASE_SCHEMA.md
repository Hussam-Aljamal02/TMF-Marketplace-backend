# TMF Marketplace - Database Schema

## Entity Relationship Diagram

```
┌─────────────────┐
│      User       │
├─────────────────┤
│ id (PK)         │
│ username        │
│ email           │
│ password        │
│ role            │  ────┐
│ first_name      │      │
│ last_name       │      │
│ created_at      │      │
│ updated_at      │      │
└─────────────────┘      │
                         │ (1:N)
                         │
┌─────────────────┐      │
│     Photo       │      │
├─────────────────┤      │
│ id (PK)         │      │
│ uploader (FK) ──┼──────┘
│ original_image  │
│ compressed_image│
│ watermarked_image│
│ title           │
│ description     │
│ capture_date    │
│ original_s3_url │
│ compressed_s3_url│
│ watermarked_s3_url│
│ created_at      │
│ updated_at      │
└─────────────────┘
```

## Tables

### 1. User Table (accounts_user)

| Column      | Type          | Constraints | Description                    |
|-------------|---------------|-------------|--------------------------------|
| id          | BigInt        | PK, Auto    | Primary key                    |
| username    | Varchar(150)  | Unique      | Username                       |
| email       | Varchar(254)  |             | Email address                  |
| password    | Varchar(128)  |             | Hashed password                |
| role        | Varchar(20)   |             | 'uploader' or 'buyer'          |
| first_name  | Varchar(150)  |             | First name                     |
| last_name   | Varchar(150)  |             | Last name                      |
| is_active   | Boolean       | Default:True| Account active status          |
| is_staff    | Boolean       | Default:False| Staff status                  |
| is_superuser| Boolean       | Default:False| Superuser status              |
| date_joined | DateTime      | Auto        | Account creation date          |
| last_login  | DateTime      | Nullable    | Last login timestamp           |
| created_at  | DateTime      | Auto        | Record creation timestamp      |
| updated_at  | DateTime      | Auto        | Record update timestamp        |

**Indexes:**
- Primary Key: `id`
- Unique: `username`

### 2. Photo Table (photos_photo)

| Column            | Type          | Constraints | Description                    |
|-------------------|---------------|-------------|--------------------------------|
| id                | BigInt        | PK, Auto    | Primary key                    |
| uploader_id       | BigInt        | FK → User   | Foreign key to User            |
| original_image    | ImageField    |             | Original uploaded image        |
| compressed_image  | ImageField    | Nullable    | Compressed version for display |
| watermarked_image | ImageField    | Nullable    | Watermarked version            |
| title             | Varchar(200)  | Nullable    | Photo title                    |
| description       | Text          | Nullable    | Photo description              |
| capture_date      | Date          | Nullable    | Date photo was taken           |
| original_s3_url   | URLField      | Nullable    | S3 URL for original image      |
| compressed_s3_url | URLField      | Nullable    | S3 URL for compressed image    |
| watermarked_s3_url| URLField      | Nullable    | S3 URL for watermarked image   |
| created_at        | DateTime      | Auto        | Upload timestamp               |
| updated_at        | DateTime      | Auto        | Last update timestamp          |

**Indexes:**
- Primary Key: `id`
- Foreign Key: `uploader_id` → `accounts_user.id` (CASCADE delete)
- Index: `created_at` (descending)

## Relationships

### User → Photo (One-to-Many)
- One User can have many Photos
- Photo.uploader_id references User.id
- On User deletion, all associated Photos are deleted (CASCADE)

## Business Rules

1. **User Roles:**
   - Users must choose either 'uploader' or 'buyer' role during registration
   - Role cannot be changed after registration

2. **Photo Metadata:**
   - Photos require three mandatory fields: `title`, `description`, `capture_date`
   - Only photos with complete metadata are visible to buyers
   - Photos without complete metadata are only visible to their uploader

3. **Photo Visibility:**
   - Buyers can only see photos where:
     - `title IS NOT NULL AND title != ''`
     - `description IS NOT NULL AND description != ''`
     - `capture_date IS NOT NULL`
   - Uploaders can see all their own photos regardless of metadata status

4. **Image Storage:**
   - Original images are stored in S3 at `photos/original/`
   - Compressed images are stored in S3 at `photos/compressed/`
   - Watermarked images are stored in S3 at `photos/watermarked/`
   - Local storage is used as fallback if S3 upload fails

## Database Queries Examples

### Get all photos visible to buyers
```sql
SELECT * FROM photos_photo
WHERE title IS NOT NULL 
  AND title != ''
  AND description IS NOT NULL 
  AND description != ''
  AND capture_date IS NOT NULL
ORDER BY created_at DESC;
```

### Get photos by uploader
```sql
SELECT * FROM photos_photo
WHERE uploader_id = ?
ORDER BY created_at DESC;
```

### Get photos with incomplete metadata
```sql
SELECT * FROM photos_photo
WHERE uploader_id = ?
  AND (title IS NULL OR title = '' 
       OR description IS NULL OR description = '' 
       OR capture_date IS NULL);
```

## Migration Notes

The database schema is managed through Django migrations:
- Run `python manage.py makemigrations` to create migration files
- Run `python manage.py migrate` to apply migrations to the database
