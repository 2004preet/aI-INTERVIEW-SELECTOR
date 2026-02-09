# Deployment Guide

## Deploy to Heroku

### Prerequisites
- Heroku CLI installed
- Git repository initialized
- GitHub/GitLab account (optional, for CI/CD)

### Step 1: Initialize Git Repository
```bash
cd /path/to/varun\ bhaia
git init
git add .
git commit -m "Initial commit: AI Interview Feedback System"
```

### Step 2: Create Heroku App
```bash
heroku login
heroku create your-app-name
```

### Step 3: Add Environment Variables (if needed)
```bash
heroku config:set SECRET_KEY="your-secret-key"
```

### Step 4: Deploy
```bash
git push heroku main
```

Or if using main branch:
```bash
git push heroku HEAD:main
```

### Step 5: Initialize Database
```bash
heroku run python
>>> from app import db
>>> db.create_all()
>>> exit()
```

## Deploy to AWS (Elastic Beanstalk)

### Prerequisites
- AWS CLI configured
- EB CLI installed

### Step 1: Initialize EB App
```bash
eb init -p python-3.9 ai-interview-system
```

### Step 2: Create Environment
```bash
eb create production
```

### Step 3: Deploy
```bash
git add .
git commit -m "Deployment commit"
eb deploy
```

### Step 4: Initialize Database
```bash
eb ssh
python
>>> from app import db
>>> db.create_all()
>>> exit()
```

## Deploy to PythonAnywhere

1. Upload files via web interface or Git
2. Create virtual environment: `/usr/local/bin/mkvirtualenv --python=/usr/bin/python3.9 mysite`
3. Install requirements: `pip install -r requirements.txt`
4. Configure WSGI file to point to app:app
5. Reload web app

## Deploy to Railway.app (Recommended - Easiest)

1. Push code to GitHub
2. Visit railway.app and connect GitHub account
3. Create new project → Select repository
4. Railway auto-detects Procfile and deploys automatically
5. Database auto-initialized on first run

## Environment Variables
Set these in your hosting platform's dashboard:
- `FLASK_ENV=production`
- `SECRET_KEY=your-secret-key-here`
- `DATABASE_URL=sqlite:///interview_feedback.db` (optional, auto-created)

## Testing Deployment Locally

```bash
# Install gunicorn
pip install gunicorn

# Test with gunicorn (simulates production)
gunicorn app:app --bind 0.0.0.0:5000
```

Then visit: http://localhost:5000

## Troubleshooting

### Port Issues
- Heroku dynamically assigns PORT via environment variable
- App now reads PORT from environment (default 5001 for local)

### Database Issues
- Database is auto-created if not exists
- Migrations handled automatically on startup

### Missing Dependencies
- All dependencies in requirements.txt
- Large ML models downloaded on first run

## Performance Notes

The ML models used are computationally intensive:
- Sentence Transformers: ~300MB
- BERT models: ~400MB
- Total size: ~700MB+ with dependencies

Recommended minimum specs:
- **RAM**: 2GB
- **CPU**: 2 cores
- **Disk**: 2GB free space

For high traffic, consider:
- Caching results
- Async task queue (Celery)
- Model compression/quantization
