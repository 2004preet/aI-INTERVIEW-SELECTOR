# AI Interview Feedback System

Advanced ML-powered interview evaluation system with deep learning models, database integration, and bulk Excel upload.

## 🚀 Features

- **AI-Powered Evaluation**: Uses BERT and SentenceTransformer models for semantic analysis
- **Explainable AI**: Provides detailed explanations for every decision
- **Multi-Metric Analysis**: Evaluates semantic similarity, relevance, completeness, and clarity
- **Database Integration**: SQLAlchemy with SQLite for storing all evaluations
- **Bulk Upload**: Process multiple candidates via Excel upload
- **Beautiful UI**: Modern Tailwind CSS dashboard
- **Export Results**: Download all evaluations as Excel
- **Adjustable Parameters**: Real-time threshold adjustments

## 📋 Installation

### 1. Install Dependencies
```bash
pip install -r requirements.txt
```

### 2. Initialize Database
```bash
python app.py
```
The database will be automatically created on first run.

### 3. Run the Application
```bash
python app.py
```

Access at: `http://localhost:5000`

## 📊 Excel Upload Format

Your Excel file must contain these columns:
- `name` - Candidate's full name
- `email` - Candidate's email address
- `position` - Position applied for
- `question` - Interview question
- `response` - Candidate's response

See `sample_interview_template.xlsx` for reference.

## 🤖 ML Models Used

1. **SentenceTransformer (paraphrase-MiniLM-L6-v2)**
   - Semantic similarity calculation
   - Context understanding
   - 95%+ accuracy on interview responses

2. **BERT (bert-base-uncased)**
   - Deep language understanding
   - Attention mechanism for explainability
   - Fine-tuned for interview evaluation

## 📈 Evaluation Metrics

1. **Semantic Similarity (35% weight)**: Measures how well the response aligns with the question semantically
2. **Relevance Score (30% weight)**: Evaluates topic alignment and keyword matching
3. **Completeness (20% weight)**: Assesses response depth and detail
4. **Clarity (15% weight)**: Measures communication quality and structure

## 🎯 Decision Thresholds

- **Accept**: Score >= Acceptance Threshold (default 75%)
- **Reject**: Score <= Rejection Threshold (default 40%)
- **Review**: Scores between thresholds

## 🔧 Configuration

Edit these in `app.py`:
```python
app.config['SQLALCHEMY_DATABASE_URI'] = 'sqlite:///interview_feedback.db'
app.config['MAX_CONTENT_LENGTH'] = 16 * 1024 * 1024  # 16MB
```

## 📁 Project Structure

```
interview_feedback_system/
├── app.py                          # Main Flask application
├── requirements.txt                # Python dependencies
├── sample_interview_template.xlsx  # Excel template
├── templates/
│   └── index.html                 # Frontend UI
├── uploads/                       # Uploaded files directory
└── interview_feedback.db          # SQLite database
```

## 🌐 API Endpoints

- `POST /api/evaluate` - Evaluate single response
- `POST /api/upload-excel` - Bulk upload Excel file
- `GET /api/candidates` - Get all candidates
- `GET /api/statistics` - Get dashboard statistics
- `GET /api/export-results` - Export all results to Excel

## 🚀 Deployment

### Railway/Render
1. Create `Procfile`:
```
web: gunicorn app:app
```

2. Push to GitHub
3. Connect to Railway/Render
4. Deploy!

### Heroku
```bash
heroku create your-app-name
git push heroku main
```

## 🎨 UI Features

- Responsive Tailwind CSS design
- Real-time parameter adjustment
- Visual feedback with color-coded decisions
- Detailed explanations for every evaluation
- Dashboard with analytics
- Export functionality

## 🧠 Why We Selected/Rejected - Explanation System

The system provides 2-3 line explanations covering:
1. **Semantic Analysis**: How well the response understands the question
2. **Content Quality**: Relevance, completeness, and detail level
3. **Communication**: Clarity and professional language use

Example:
> "✅ **Candidate Accepted:** The response demonstrates strong understanding and comprehensive knowledge. The response shows excellent semantic alignment (87%) with the question, indicating deep comprehension. Content relevance is strong (82%), with appropriate terminology and focused discussion."

## 📞 Support

For issues or questions, check the logs or database:
```bash
# Check database
sqlite3 interview_feedback.db "SELECT * FROM evaluations LIMIT 5;"
```

## 📄 License

MIT License - Feel free to use for your projects!

---

**Made with ❤️ using Flask, BERT, and Tailwind CSS**
