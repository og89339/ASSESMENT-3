Mini Social Media Feed API
A backend API for a simple social media app built with FastAPI, SQLAlchemy ORM, and PostgreSQL.
Features
✅ User registration with username and email
✅ Create posts with optional image uploads
✅ List all posts (feed)
✅ Filter posts by user
✅ Like/unlike posts (toggle behavior)
✅ Automatic database table creation
✅ Static file serving for uploaded images
Project Structure
plain
Copy
.
├── main.py              # Main application with all endpoints
├── requirements.txt     # Python dependencies
├── .env      # Environment variables template
├── uploads/             # Directory for uploaded images (auto-created)
└── README.md           # This file
Setup Instructions
1. Install PostgreSQL
Make sure you have PostgreSQL installed locally:
bash
Copy
# macOS (using Homebrew)
brew install postgresql
brew services start postgresql

# Ubuntu/Debian
sudo apt-get install postgresql postgresql-contrib
sudo service postgresql start

# Windows
# Download and install from https://www.postgresql.org/download/windows/
2. Create Database
bash
Copy
# Connect to PostgreSQL
psql -U postgres

# Create database
CREATE DATABASE socialmedia;

# Exit
\q
3. Setup Environment Variables
bash
Copy
# Copy the example file
cp .env.example .env

# Edit .env with your database credentials
nano .env
Default .env:
plain
Copy
DATABASE_URL=postgresql://postgres:postgres@localhost:5432/socialmedia
UPLOAD_DIR=uploads
4. Install Python Dependencies
bash
Copy
# Create virtual environment (recommended)
python -m venv venv

# Activate virtual environment
# macOS/Linux:
source venv/bin/activate
# Windows:
venv\Scripts\activate

# Install dependencies
pip install -r requirements.txt
5. Run the Application
bash
Copy
# Run with uvicorn
uvicorn main:app --reload

# Or run directly
python main.py
The API will be available at: http://localhost:8000
Interactive docs: http://localhost:8000/docs
API Endpoints
Users
Table
Method	Endpoint	Description
POST	/users/	Register a new user
GET	/users/	List all users
GET	/users/{username}/posts	Get all posts by a user
Posts
Table
Method	Endpoint	Description
POST	/posts/	Create a new post (with optional image)
GET	/posts/	List all posts (feed)
GET	/posts/{post_id}	Get a specific post
DELETE	/posts/{post_id}	Delete a post
POST	/posts/{post_id}/like	Like/unlike a post
Utility
Table
Method	Endpoint	Description
GET	/health	Health check
GET	/uploads/{filename}	Serve uploaded images
Usage Examples
1. Register a User
bash
Copy
curl -X POST "http://localhost:8000/users/" \
  -H "Content-Type: application/json" \
  -d '{
    "username": "rilwan",
    "email": "ogadekule@gmail.com"
  }'
2. Create a Post (without image)
bash
Copy
curl -X POST "http://localhost:8000/posts/" \
  -F "username=rilwan" \
  -F "title=My First Post" \
  -F "content=Hello, this is my first post!"
3. Create a Post (with image)
bash
Copy
curl -X POST "http://localhost:8000/posts/" \
  -F "username=rilwan" \
  -F "title=My Photo" \
  -F "content=Check out this image!" \
  -F "image=@/path/to/your/image.jpg"
4. List All Posts
bash
Copy
curl "http://localhost:8000/posts/"
5. Get User's Posts
bash
Copy
curl "http://localhost:8000/users/rilwan/posts"
6. Like a Post
bash
Copy
curl -X POST "http://localhost:8000/posts/1/like?username=rilwan"
Calling the same endpoint again will unlike the post (toggle behavior).
Data Models
User
username (string, unique, primary identifier)
email (string, unique)
created_at (datetime)
Post
id (integer, auto-increment)
username (foreign key to User)
title (string)
content (string)
image_filename (string, optional)
created_at (datetime)
likes (computed property - count of likes)
Like
id (integer, auto-increment)
post_id (foreign key to Post)
username (foreign key to User)
created_at (datetime)
Constraint: User can only like a post once
Database Relationships
plain
Copy
User ||--o{ Post : creates
User ||--o{ Like : makes
Post ||--o{ Like : receives
Features Implemented
SQLAlchemy ORM: All database operations use SQLAlchemy ORM with proper relationships
Environment Variables: Database URL and upload directory configurable via .env
File Uploads: Support for image uploads with validation (jpg, jpeg, png, gif, webp)
Duplicate Prevention: Users can't register twice, can't like same post twice
Cascade Deletes: When user is deleted, their posts and likes are removed
Static File Serving: Uploaded images accessible via /uploads/{filename}
Toggle Likes: Like endpoint toggles between like/unlike
Input Validation: Pydantic models validate all inputs
Error Handling: Proper HTTP error codes and messages
Interactive Docs: Swagger UI at /docs for testing
Testing with Swagger UI
Visit http://localhost:8000/docs to test all endpoints interactively:
Expand any endpoint
Click "Try it out"
Fill in parameters
Click "Execute"
Notes
The API uses username as the primary user identifier (not ID)
Images are stored locally in the uploads/ directory
Database tables are auto-created on first run
In production, add proper authentication (JWT/OAuth2)
For production, use a proper file storage service (AWS S3, etc.)