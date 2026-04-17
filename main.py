"""
Mini Social Media Feed API
FastAPI + SQLAlchemy ORM + PostgreSQL
"""

from fastapi import FastAPI, File, UploadFile, Form, HTTPException, Depends, Query
from fastapi.staticfiles import StaticFiles
from sqlalchemy import create_engine, Column, Integer, String, ForeignKey, DateTime, UniqueConstraint
from sqlalchemy.ext.declarative import declarative_base
from sqlalchemy.orm import sessionmaker, Session, relationship
from pydantic import BaseModel, EmailStr
from typing import Optional, List
from datetime import datetime
import os
import shutil
from pathlib import Path

# ==================== CONFIGURATION ====================
# Load from environment variables (with defaults for local development)
DATABASE_URL = os.getenv("DATABASE_URL", "postgresql://postgres@localhost:5432/socialmedia")
UPLOAD_DIR = os.getenv("UPLOAD_DIR", "uploads")

# Create uploads directory if it doesn't exist
Path(UPLOAD_DIR).mkdir(exist_ok=True)

# ==================== DATABASE SETUP ====================
engine = create_engine(DATABASE_URL)
SessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)
Base = declarative_base()

# ==================== DATABASE MODELS ====================
class UserDB(Base):
    __tablename__ = "users"

    id = Column(Integer, primary_key=True, index=True)
    username = Column(String(50), unique=True, index=True, nullable=False)
    email = Column(String(100), unique=True, index=True, nullable=False)
    created_at = Column(DateTime, default=datetime.utcnow)

    # Relationships
    posts = relationship("PostDB", back_populates="author", cascade="all, delete-orphan")
    likes = relationship("LikeDB", back_populates="user", cascade="all, delete-orphan")

class PostDB(Base):
    __tablename__ = "posts"

    id = Column(Integer, primary_key=True, index=True)
    username = Column(String(50), ForeignKey("users.username"), nullable=False)
    title = Column(String(200), nullable=False)
    content = Column(String(2000), nullable=False)
    image_filename = Column(String(255), nullable=True)
    created_at = Column(DateTime, default=datetime.utcnow)

    # Relationships
    author = relationship("UserDB", back_populates="posts")
    likes = relationship("LikeDB", back_populates="post", cascade="all, delete-orphan")

    @property
    def like_count(self):
        return len(self.likes)

class LikeDB(Base):
    __tablename__ = "likes"

    id = Column(Integer, primary_key=True, index=True)
    post_id = Column(Integer, ForeignKey("posts.id"), nullable=False)
    username = Column(String(50), ForeignKey("users.username"), nullable=False)
    created_at = Column(DateTime, default=datetime.utcnow)

    # Relationships
    post = relationship("PostDB", back_populates="likes")
    user = relationship("UserDB", back_populates="likes")

    # Ensure a user can only like a post once
    __table_args__ = (
        UniqueConstraint('post_id', 'username', name='unique_user_post_like'),
    )

# Create all tables
Base.metadata.create_all(bind=engine)

# ==================== PYDANTIC SCHEMAS ====================
class UserCreate(BaseModel):
    username: str
    email: EmailStr

class UserResponse(BaseModel):
    username: str
    email: str
    created_at: datetime

    class Config:
        from_attributes = True

class PostResponse(BaseModel):
    id: int
    username: str
    title: str
    content: str
    image_filename: Optional[str] = None
    likes: int
    created_at: datetime

    class Config:
        from_attributes = True

class PostCreateResponse(BaseModel):
    id: int
    username: str
    title: str
    content: str
    image_filename: Optional[str] = None
    likes: int
    message: str

class LikeResponse(BaseModel):
    message: str
    post_id: int
    total_likes: int

# ==================== DEPENDENCY ====================
def get_db():
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()

# ==================== FASTAPI APP ====================
app = FastAPI(
    title="Mini Social Media Feed API",
    description="A simple social media API with user registration, posts, and likes",
    version="1.0.0"
)

# Serve uploaded images statically
app.mount("/uploads", StaticFiles(directory=UPLOAD_DIR), name="uploads")

# ==================== API ENDPOINTS ====================

# ROOT ENDPOINT - Fixes the 404 error when visiting http://localhost:8000/
@app.get("/")
def root():
    """API root - returns available endpoints"""
    return {
        "message": "Mini Social Media Feed API is running!",
        "version": "1.0.0",
        "docs_url": "http://localhost:8000/docs",
        "health_check": "http://localhost:8000/health",
        "endpoints": {
            "users": {
                "register": "POST /users/ - Body: {username, email}",
                "list_all": "GET /users/",
                "get_posts": "GET /users/{username}/posts"
            },
            "posts": {
                "create": "POST /posts/ - Form: username, title, content, optional image file",
                "list_all": "GET /posts/",
                "get_one": "GET /posts/{post_id}",
                "delete": "DELETE /posts/{post_id}?username={username}",
                "like": "POST /posts/{post_id}/like?username={username}"
            }
        }
    }

# ✅ POST /users/ - Register a user
@app.post("/users/", response_model=UserResponse, status_code=201)
def create_user(user: UserCreate, db: Session = Depends(get_db)):
    """Register a new user"""
    # Check if username already exists
    existing_user = db.query(UserDB).filter(UserDB.username == user.username).first()
    if existing_user:
        raise HTTPException(status_code=400, detail="Username already registered")

    # Check if email already exists
    existing_email = db.query(UserDB).filter(UserDB.email == user.email).first()
    if existing_email:
        raise HTTPException(status_code=400, detail="Email already registered")

    # Create new user
    db_user = UserDB(username=user.username, email=user.email)
    db.add(db_user)
    db.commit()
    db.refresh(db_user)

    return db_user

# ✅ POST /posts/ - Create a post (supports file upload)
@app.post("/posts/", response_model=PostCreateResponse, status_code=201)
def create_post(
    username: str = Form(...),
    title: str = Form(...),
    content: str = Form(...),
    image: Optional[UploadFile] = File(None),
    db: Session = Depends(get_db)
):
    """Create a new post with optional image upload"""
    # Verify user exists
    user = db.query(UserDB).filter(UserDB.username == username).first()
    if not user:
        raise HTTPException(status_code=404, detail="User not found")

    # Handle image upload
    image_filename = None
    if image and image.filename:
        # Validate file type
        allowed_extensions = {'.jpg', '.jpeg', '.png', '.gif', '.webp'}
        file_ext = Path(image.filename).suffix.lower()
        if file_ext not in allowed_extensions:
            raise HTTPException(
                status_code=400, 
                detail=f"Invalid file type. Allowed: {allowed_extensions}"
            )

        # Generate unique filename
        timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
        image_filename = f"{username}_{timestamp}_{image.filename}"
        file_path = os.path.join(UPLOAD_DIR, image_filename)

        # Save file
        with open(file_path, "wb") as buffer:
            shutil.copyfileobj(image.file, buffer)

    # Create post
    db_post = PostDB(
        username=username,
        title=title,
        content=content,
        image_filename=image_filename
    )
    db.add(db_post)
    db.commit()
    db.refresh(db_post)

    return {
        "id": db_post.id,
        "username": db_post.username,
        "title": db_post.title,
        "content": db_post.content,
        "image_filename": db_post.image_filename,
        "likes": 0,
        "message": "Post created successfully"
    }

# ✅ GET /posts/ - List all posts
@app.get("/posts/", response_model=List[PostResponse])
def list_all_posts(
    skip: int = 0,
    limit: int = 100,
    db: Session = Depends(get_db)
):
    """List all posts with pagination"""
    posts = db.query(PostDB).offset(skip).limit(limit).all()

    # Format response with like count
    result = []
    for post in posts:
        result.append({
            "id": post.id,
            "username": post.username,
            "title": post.title,
            "content": post.content,
            "image_filename": post.image_filename,
            "likes": post.like_count,
            "created_at": post.created_at
        })

    return result

# ✅ GET /users/{username}/posts - List all posts by a user
@app.get("/users/{username}/posts", response_model=List[PostResponse])
def list_user_posts(
    username: str,
    skip: int = 0,
    limit: int = 100,
    db: Session = Depends(get_db)
):
    """List all posts by a specific user"""
    # Verify user exists
    user = db.query(UserDB).filter(UserDB.username == username).first()
    if not user:
        raise HTTPException(status_code=404, detail="User not found")

    posts = db.query(PostDB).filter(PostDB.username == username).offset(skip).limit(limit).all()

    # Format response with like count
    result = []
    for post in posts:
        result.append({
            "id": post.id,
            "username": post.username,
            "title": post.title,
            "content": post.content,
            "image_filename": post.image_filename,
            "likes": post.like_count,
            "created_at": post.created_at
        })

    return result

# ✅ POST /posts/{post_id}/like - Like a post
@app.post("/posts/{post_id}/like", response_model=LikeResponse)
def like_post(
    post_id: int,
    username: str = Query(..., description="Username of user liking the post"),
    db: Session = Depends(get_db)
):
    """Like a post (prevents duplicate likes from same user)"""
    # Verify post exists
    post = db.query(PostDB).filter(PostDB.id == post_id).first()
    if not post:
        raise HTTPException(status_code=404, detail="Post not found")

    # Verify user exists
    user = db.query(UserDB).filter(UserDB.username == username).first()
    if not user:
        raise HTTPException(status_code=404, detail="User not found")

    # Check if user already liked this post
    existing_like = db.query(LikeDB).filter(
        LikeDB.post_id == post_id,
        LikeDB.username == username
    ).first()

    if existing_like:
        # Unlike (toggle behavior)
        db.delete(existing_like)
        db.commit()
        # Refresh post to get updated like count
        db.refresh(post)
        return {
            "message": "Post unliked",
            "post_id": post_id,
            "total_likes": post.like_count
        }

    # Create new like
    new_like = LikeDB(post_id=post_id, username=username)
    db.add(new_like)
    db.commit()
    db.refresh(post)  # Refresh to get updated like count

    return {
        "message": "Post liked successfully",
        "post_id": post_id,
        "total_likes": post.like_count
    }

# Additional utility endpoints
@app.get("/users/", response_model=List[UserResponse])
def list_users(skip: int = 0, limit: int = 100, db: Session = Depends(get_db)):
    """List all registered users"""
    users = db.query(UserDB).offset(skip).limit(limit).all()
    return users

@app.get("/posts/{post_id}", response_model=PostResponse)
def get_post(post_id: int, db: Session = Depends(get_db)):
    """Get a specific post by ID"""
    post = db.query(PostDB).filter(PostDB.id == post_id).first()
    if not post:
        raise HTTPException(status_code=404, detail="Post not found")

    return {
        "id": post.id,
        "username": post.username,
        "title": post.title,
        "content": post.content,
        "image_filename": post.image_filename,
        "likes": post.like_count,
        "created_at": post.created_at
    }

@app.delete("/posts/{post_id}")
def delete_post(
    post_id: int, 
    username: str = Query(..., description="Username of post owner"), 
    db: Session = Depends(get_db)
):
    """Delete a post (only by the author)"""
    post = db.query(PostDB).filter(PostDB.id == post_id).first()
    if not post:
        raise HTTPException(status_code=404, detail="Post not found")

    if post.username != username:
        raise HTTPException(status_code=403, detail="Not authorized to delete this post")

    # Delete associated image if exists
    if post.image_filename:
        image_path = os.path.join(UPLOAD_DIR, post.image_filename)
        if os.path.exists(image_path):
            os.remove(image_path)

    db.delete(post)
    db.commit()

    return {"message": "Post deleted successfully"}

# Health check
@app.get("/health")
def health_check():
    return {"status": "healthy", "service": "Mini Social Media Feed API"}

if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=8000)