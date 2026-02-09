from flask import Flask, request, jsonify, render_template, send_file
from flask_cors import CORS
from flask_sqlalchemy import SQLAlchemy
from datetime import datetime
import torch
from sentence_transformers import SentenceTransformer, util
from transformers import AutoTokenizer, AutoModelForSequenceClassification, AutoModel, pipeline
import numpy as np
import pandas as pd
import re
import os
from werkzeug.utils import secure_filename
import json
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.metrics.pairwise import cosine_similarity

app = Flask(__name__)
CORS(app)

# Configuration
app.config['SQLALCHEMY_DATABASE_URI'] = 'sqlite:///interview_feedback.db'
app.config['SQLALCHEMY_TRACK_MODIFICATIONS'] = False
app.config['UPLOAD_FOLDER'] = 'uploads'
app.config['MAX_CONTENT_LENGTH'] = 16 * 1024 * 1024  # 16MB max file size
app.config['SECRET_KEY'] = 'your-secret-key-here'

ALLOWED_EXTENSIONS = {'xlsx', 'xls', 'csv'}

# Initialize database
db = SQLAlchemy(app)

# Load ML models with advanced architectures and ensembles
print("Loading ML models... (this may take 30-60 seconds on first run)")
sentence_model = SentenceTransformer('all-MiniLM-L6-v2')  # Fast, reliable sentence embeddings
tokenizer = AutoTokenizer.from_pretrained('distilbert-base-uncased')  # More reliable tokenizer
bert_model = AutoModel.from_pretrained('distilbert-base-uncased')  # Faster model
qa_pipeline = pipeline("question-answering", model="distilbert-base-cased-distilled-squad")  # Reliable QA
sentiment_pipeline = pipeline("sentiment-analysis", model="distilbert-base-uncased-finetuned-sst-2-english")
zero_shot_classifier = pipeline("zero-shot-classification", model="facebook/bart-large-mnli")  # For response classification
print("✅ All ML models loaded successfully!")

# Database Models
class Candidate(db.Model):
    __tablename__ = 'candidates'

    id = db.Column(db.Integer, primary_key=True)
    name = db.Column(db.String(100), nullable=False)
    email = db.Column(db.String(120), unique=True, nullable=False)
    position = db.Column(db.String(100))
    created_at = db.Column(db.DateTime, default=datetime.utcnow)

    evaluations = db.relationship('Evaluation', backref='candidate', lazy=True, cascade='all, delete-orphan')

    def to_dict(self):
        return {
            'id': self.id,
            'name': self.name,
            'email': self.email,
            'position': self.position,
            'created_at': self.created_at.isoformat()
        }

class Evaluation(db.Model):
    __tablename__ = 'evaluations'

    id = db.Column(db.Integer, primary_key=True)
    candidate_id = db.Column(db.Integer, db.ForeignKey('candidates.id'), nullable=False)
    question = db.Column(db.Text, nullable=False)
    response = db.Column(db.Text, nullable=False)
    decision = db.Column(db.String(20), nullable=False)  # ACCEPT, REJECT, REVIEW
    confidence_score = db.Column(db.Float, nullable=False)
    semantic_similarity = db.Column(db.Float)
    relevance_score = db.Column(db.Float)
    completeness_score = db.Column(db.Float)
    clarity_score = db.Column(db.Float)
    explanation = db.Column(db.Text)
    feedback_json = db.Column(db.Text)
    accept_reasons = db.Column(db.Text)  # JSON list of acceptance reasons
    reject_reasons = db.Column(db.Text)  # JSON list of rejection reasons
    created_at = db.Column(db.DateTime, default=datetime.utcnow)

    def to_dict(self):
        return {
            'id': self.id,
            'candidate_id': self.candidate_id,
            'question': self.question,
            'response': self.response,
            'decision': self.decision,
            'confidence_score': self.confidence_score,
            'semantic_similarity': self.semantic_similarity,
            'relevance_score': self.relevance_score,
            'completeness_score': self.completeness_score,
            'clarity_score': self.clarity_score,
            'explanation': self.explanation,
            'feedback_json': self.feedback_json,
            'accept_reasons': json.loads(self.accept_reasons) if self.accept_reasons else [],
            'reject_reasons': json.loads(self.reject_reasons) if self.reject_reasons else [],
            'created_at': self.created_at.isoformat()
        }

class Question(db.Model):
    __tablename__ = 'questions'

    id = db.Column(db.Integer, primary_key=True)
    title = db.Column(db.String(200), nullable=False)
    text = db.Column(db.Text, nullable=False)
    category = db.Column(db.String(100))
    difficulty = db.Column(db.String(20))  # EASY, MEDIUM, HARD
    created_at = db.Column(db.DateTime, default=datetime.utcnow)

    def to_dict(self):
        return {
            'id': self.id,
            'title': self.title,
            'text': self.text,
            'category': self.category,
            'difficulty': self.difficulty
        }

class InterviewEvaluator:
    def __init__(self):
        self.sentence_model = sentence_model
        self.tokenizer = tokenizer
        self.bert_model = bert_model
        self.qa_pipeline = qa_pipeline
        self.sentiment_pipeline = sentiment_pipeline
        self.zero_shot_classifier = zero_shot_classifier

    def calculate_semantic_similarity(self, question, response):
        """Advanced semantic similarity using ensemble of methods"""
        # Method 1: Sentence Transformers (All-MiniLM)
        q_embedding = self.sentence_model.encode(question, convert_to_tensor=True)
        r_embedding = self.sentence_model.encode(response, convert_to_tensor=True)
        st_similarity = util.cos_sim(q_embedding, r_embedding).item() * 100

        # Method 2: BERT embeddings similarity
        q_tokens = self.tokenizer(question, return_tensors="pt", truncation=True, max_length=512)
        r_tokens = self.tokenizer(response, return_tensors="pt", truncation=True, max_length=512)
        
        with torch.no_grad():
            q_output = self.bert_model(**q_tokens)
            r_output = self.bert_model(**r_tokens)
        
        # Use [CLS] token embedding
        q_cls = q_output.last_hidden_state[:, 0, :].numpy()
        r_cls = r_output.last_hidden_state[:, 0, :].numpy()
        
        bert_similarity = cosine_similarity(q_cls, r_cls)[0][0] * 100

        # Ensemble with weighted averaging
        final_similarity = (st_similarity * 0.6) + (bert_similarity * 0.4)
        return round(min(final_similarity, 100), 2)

    def calculate_advanced_relevance(self, question, response):
        """Multi-method relevance calculation"""
        # Method 1: TF-IDF based relevance
        tfidf = TfidfVectorizer(max_features=100, stop_words='english').fit_transform([question, response])
        tfidf_similarity = cosine_similarity(tfidf[0:1], tfidf[1:2])[0][0] * 100

        # Method 2: Semantic relevance with embeddings
        q_embedding = self.sentence_model.encode(question)
        r_embedding = self.sentence_model.encode(response)
        semantic_relevance = np.dot(q_embedding, r_embedding) / (np.linalg.norm(q_embedding) * np.linalg.norm(r_embedding) + 1e-8) * 100

        # Method 3: Advanced keyword matching with weights
        q_words = set(re.findall(r'\b\w{3,}\b', question.lower()))  # Words of length 3+
        r_words = set(re.findall(r'\b\w{3,}\b', response.lower()))
        
        stop_words = {'the', 'and', 'for', 'are', 'but', 'you', 'all', 'can', 'her', 'was', 'one', 'our', 'out', 'day', 'get', 'has', 'him', 'his', 'how', 'its', 'may', 'new', 'now', 'old', 'see', 'two', 'way', 'who', 'boy', 'did', 'car', 'let', 'put', 'say', 'she', 'too', 'use'}
        
        q_words = q_words - stop_words
        r_words = r_words - stop_words
        
        if q_words:
            keyword_overlap = len(q_words.intersection(r_words)) / len(q_words) * 100
        else:
            keyword_overlap = 50

        # Ensemble combination
        final_relevance = (tfidf_similarity * 0.35) + (semantic_relevance * 0.45) + (keyword_overlap * 0.20)
        return round(min(final_relevance, 100), 2)

    def calculate_advanced_completeness(self, response):
        """Sophisticated completeness assessment"""
        word_count = len(response.split())
        sentence_count = len(re.findall(r'[.!?]+', response))
        
        # Base score on word count with better thresholds
        if word_count < 40:
            score = 25
        elif word_count < 80:
            score = 45
        elif word_count < 150:
            score = 70
        elif word_count < 250:
            score = 85
        elif word_count < 400:
            score = 92
        else:
            score = 96

        # Structure analysis - multiple paragraphs
        paragraphs = [p.strip() for p in response.split('\n') if p.strip()]
        structure_score = min(len(paragraphs) * 5, 15)
        score += structure_score

        # Sentence structure diversity
        avg_words_per_sentence = word_count / max(sentence_count, 1)
        if 15 <= avg_words_per_sentence <= 25:
            score += 5

        # Evidence and examples detection (more comprehensive)
        evidence_markers = ['example', 'instance', 'such as', 'like', 'for example', 'demonstrated', 'achieved', 'implemented', 'developed', 'evidence', 'proof', 'case study', 'project', 'experience', 'results', 'outcome', 'solution', 'approach']
        evidence_count = sum(response.lower().count(marker) for marker in evidence_markers)
        score += min(evidence_count * 2, 12)

        # Elaboration depth
        elaboration_words = ['furthermore', 'moreover', 'additionally', 'also', 'however', 'therefore', 'thus', 'hence', 'consequently', 'similarly', 'although', 'meanwhile']
        elaboration_count = sum(response.lower().count(word) for word in elaboration_words)
        score += min(elaboration_count * 2, 8)

        # Technical depth indicator
        technical_indicators = ['algorithm', 'framework', 'architecture', 'methodology', 'analysis', 'optimization', 'integration', 'development', 'testing', 'deployment']
        technical_count = sum(response.lower().count(ind) for ind in technical_indicators)
        score += min(technical_count * 1.5, 10)

        return round(min(score, 100), 2)

    def calculate_advanced_clarity(self, response):
        """Advanced clarity analysis"""
        sentences = re.split(r'[.!?]+', response)
        sentences = [s.strip() for s in sentences if s.strip()]

        if not sentences:
            return 0

        # Sentence length analysis
        sentence_lengths = [len(s.split()) for s in sentences]
        avg_sentence_length = np.mean(sentence_lengths) if sentence_lengths else 0
        std_sentence_length = np.std(sentence_lengths) if len(sentence_lengths) > 1 else 0
        
        # Optimal: 12-22 words per sentence
        length_score = 90 if 12 <= avg_sentence_length <= 22 else (75 if 8 <= avg_sentence_length <= 28 else 60)
        
        # Penalize extreme variance in sentence length
        if std_sentence_length > 15:
            length_score -= 10

        # Filler and unnecessary words
        filler_words = ['um', 'uh', 'like', 'you know', 'basically', 'actually', 'literally', 'very', 'really', 'just', 'kind of', 'sort of', 'i mean']
        filler_count = sum(response.lower().count(word) for word in filler_words)
        clarity = length_score - min(filler_count * 2, 15)

        # Professional terminology bonus
        professional_terms = ['demonstrated', 'implemented', 'achieved', 'managed', 'developed', 'analyzed', 'designed', 'optimized', 'evaluated', 'systematically', 'efficiently', 'effectively', 'strategically']
        professional_count = sum(response.lower().count(term) for term in professional_terms)
        clarity += min(professional_count * 2, 15)

        # Passive voice penalty
        passive_indicators = re.findall(r'\bwas\s+\w+ed\b|\bwere\s+\w+ed\b|\bis\s+\w+ed\b|\bbeing\b', response.lower())
        passive_penalty = min(len(passive_indicators) * 2, 12)
        clarity -= passive_penalty

        # Punctuation and formatting bonus
        if ':' in response or response.count(',') > 3:
            clarity += 5

        return round(max(min(clarity, 100), 0), 2)

    def classify_response_type(self, response):
        """Classify response type using zero-shot classification"""
        try:
            labels = ["technical", "behavioral", "strategic", "analytical", "creative", "descriptive"]
            result = self.zero_shot_classifier(response[:512], labels)
            return result['labels'][0], result['scores'][0]
        except:
            return "unclassified", 0.5

    def analyze_response_sentiment(self, response):
        """Analyze sentiment and professionalism"""
        try:
            result = self.sentiment_pipeline(response[:512])[0]
            return result['label'], result['score']
        except:
            return "NEUTRAL", 0.5

    def calculate_technical_depth(self, response):
        """Calculate technical depth score"""
        technical_keywords = {
            'algorithm': 2, 'framework': 2, 'architecture': 2, 'methodology': 1.5,
            'database': 2, 'api': 2, 'sdk': 2, 'library': 1.5, 'module': 1.5,
            'optimization': 2, 'performance': 1.5, 'scalability': 2, 'security': 2,
            'integration': 2, 'deployment': 2, 'testing': 1.5, 'debugging': 1.5,
            'monitoring': 1.5, 'logging': 1.5, 'cache': 2, 'queue': 1.5
        }
        
        depth_score = 0
        response_lower = response.lower()
        for keyword, weight in technical_keywords.items():
            depth_score += response_lower.count(keyword) * weight
        
        # Normalize to 0-100
        return round(min((depth_score / max(len(response.split()) / 5, 1)) * 100, 100), 2)

    def generate_accept_reasons(self, metrics, decision):
        """Generate detailed acceptance reasons"""
        reasons = []

        if metrics['semantic_similarity'] >= 85:
            reasons.append(f"✅ Outstanding comprehension ({metrics['semantic_similarity']}%) - Response demonstrates exceptional understanding and deep insight")
        elif metrics['semantic_similarity'] >= 75:
            reasons.append(f"✅ Excellent comprehension ({metrics['semantic_similarity']}%) - Response shows strong alignment with question intent")
        elif metrics['semantic_similarity'] >= 65:
            reasons.append(f"✅ Good comprehension ({metrics['semantic_similarity']}%) - Response adequately addresses the core concepts")

        if metrics['relevance'] >= 80:
            reasons.append(f"✅ Highly relevant and focused ({metrics['relevance']}%) - Response maintains strong topical alignment with professional terminology")
        elif metrics['relevance'] >= 70:
            reasons.append(f"✅ Relevant and well-structured ({metrics['relevance']}%) - Response addresses key requirements effectively")

        if metrics['completeness'] >= 80:
            reasons.append(f"✅ Comprehensive and thorough ({metrics['completeness']}%) - Response includes multiple examples, evidence, and detailed elaboration")
        elif metrics['completeness'] >= 70:
            reasons.append(f"✅ Adequately detailed ({metrics['completeness']}%) - Response covers major aspects with sufficient examples")

        if metrics['clarity'] >= 85:
            reasons.append(f"✅ Exceptional clarity ({metrics['clarity']}%) - Excellent sentence structure and professional communication")
        elif metrics['clarity'] >= 75:
            reasons.append(f"✅ Clear and professional ({metrics['clarity']}%) - Well-organized with proper terminology and formatting")

        if not reasons:
            reasons.append("✅ Overall strong performance meeting acceptance criteria")

        return reasons[:4]

    def generate_reject_reasons(self, metrics, decision):
        """Generate detailed rejection reasons"""
        reasons = []

        if metrics['semantic_similarity'] < 55:
            reasons.append(f"❌ Poor comprehension ({metrics['semantic_similarity']}%) - Response fails to adequately address the question scope")
        elif metrics['semantic_similarity'] < 65:
            reasons.append(f"❌ Weak comprehension ({metrics['semantic_similarity']}%) - Response lacks understanding of key concepts")

        if metrics['relevance'] < 50:
            reasons.append(f"❌ Off-topic or irrelevant ({metrics['relevance']}%) - Response does not align with question requirements")
        elif metrics['relevance'] < 60:
            reasons.append(f"❌ Insufficient relevance ({metrics['relevance']}%) - Response includes significant off-topic information")

        if metrics['completeness'] < 55:
            reasons.append(f"❌ Severely incomplete ({metrics['completeness']}%) - Response lacks examples, evidence, and depth")
        elif metrics['completeness'] < 65:
            reasons.append(f"❌ Inadequate detail ({metrics['completeness']}%) - Response needs more comprehensive coverage")

        if metrics['clarity'] < 65:
            reasons.append(f"❌ Poor clarity and structure ({metrics['clarity']}%) - Response has unclear organization or excessive filler language")
        elif metrics['clarity'] < 75:
            reasons.append(f"❌ Moderate clarity issues ({metrics['clarity']}%) - Response structure could be significantly improved")

        if not reasons:
            reasons.append("❌ Failed to meet minimum acceptance threshold")

        return reasons[:4]

    def evaluate(self, question, response, accept_threshold, reject_threshold, confidence_weight):
        """Main evaluation function with ensemble deep learning"""
        # Calculate all metrics using advanced methods
        semantic_sim = self.calculate_semantic_similarity(question, response)
        relevance = self.calculate_advanced_relevance(question, response)
        completeness = self.calculate_advanced_completeness(response)
        clarity = self.calculate_advanced_clarity(response)
        technical_depth = self.calculate_technical_depth(response)
        sentiment, sentiment_score = self.analyze_response_sentiment(response)
        response_type, type_confidence = self.classify_response_type(response)

        # Enhanced weighted scoring
        weights = {
            'semantic': 0.30,
            'relevance': 0.28,
            'completeness': 0.22,
            'clarity': 0.15,
            'technical': 0.05
        }

        overall_score = (
            semantic_sim * weights['semantic'] +
            relevance * weights['relevance'] +
            completeness * weights['completeness'] +
            clarity * weights['clarity'] +
            technical_depth * weights['technical']
        )

        # Apply confidence weight with better scaling
        confidence_factor = 1 + ((confidence_weight - 5) * 0.025)
        adjusted_score = overall_score * confidence_factor

        # Decision logic with improved thresholds
        if adjusted_score >= accept_threshold:
            decision = 'ACCEPT'
        elif adjusted_score <= reject_threshold:
            decision = 'REJECT'
        else:
            decision = 'REVIEW'

        # Generate structured reasons
        accept_reasons = self.generate_accept_reasons({
            'semantic_similarity': semantic_sim,
            'relevance': relevance,
            'completeness': completeness,
            'clarity': clarity
        }, decision) if decision == 'ACCEPT' else []

        reject_reasons = self.generate_reject_reasons({
            'semantic_similarity': semantic_sim,
            'relevance': relevance,
            'completeness': completeness,
            'clarity': clarity
        }, decision) if decision == 'REJECT' else []

        # Generate comprehensive explanation
        explanation = self.generate_explanation(
            question, response, semantic_sim, relevance, 
            completeness, clarity, decision, accept_reasons, reject_reasons
        )

        # Generate detailed feedback
        feedback = self.generate_feedback(semantic_sim, relevance, completeness, clarity, technical_depth)

        return {
            'decision': decision,
            'confidence': round(adjusted_score, 2),
            'metrics': {
                'semantic_similarity': semantic_sim,
                'relevance': relevance,
                'completeness': completeness,
                'clarity': clarity,
                'technical_depth': technical_depth
            },
            'explanation': explanation,
            'feedback': feedback,
            'accept_reasons': accept_reasons,
            'reject_reasons': reject_reasons,
            'sentiment': sentiment,
            'sentiment_score': round(sentiment_score, 2),
            'response_type': response_type,
            'type_confidence': round(type_confidence, 2)
        }

    def generate_explanation(self, question, response, semantic, relevance, completeness, clarity, decision, accept_reasons, reject_reasons):
        """Generate comprehensive explanation"""
        explanation_parts = []

        if decision == 'ACCEPT':
            explanation_parts.append("✅ ACCEPTED: The response demonstrates exceptional quality meeting or exceeding expectations.")
            explanation_parts.extend(accept_reasons)
        elif decision == 'REJECT':
            explanation_parts.append("❌ REJECTED: The response does not meet the required quality and competency standards.")
            explanation_parts.extend(reject_reasons)
        else:
            explanation_parts.append("⚠️ UNDER REVIEW: The response shows potential but requires careful evaluation.")

        return " | ".join(explanation_parts)

    def generate_feedback(self, semantic, relevance, completeness, clarity, technical_depth):
        """Generate comprehensive feedback items"""
        feedback = []

        # Semantic understanding feedback
        if semantic >= 85:
            feedback.append({
                'icon': '✅',
                'title': 'Exceptional Comprehension',
                'description': 'Response demonstrates outstanding understanding with nuanced insights and deep knowledge.'
            })
        elif semantic >= 70:
            feedback.append({
                'icon': '✅',
                'title': 'Strong Understanding',
                'description': 'Response shows solid comprehension of the question with relevant insights.'
            })
        elif semantic >= 50:
            feedback.append({
                'icon': '⚡',
                'title': 'Moderate Understanding',
                'description': 'Response addresses the question but could demonstrate deeper comprehension of key concepts.'
            })
        else:
            feedback.append({
                'icon': '⚠️',
                'title': 'Comprehension Gap',
                'description': 'Response does not adequately address the core question. Recommend revisiting key concepts.'
            })

        # Relevance feedback
        if relevance >= 80:
            feedback.append({
                'icon': '🎯',
                'title': 'Highly Relevant & Focused',
                'description': 'Excellent topical alignment with appropriate technical terminology and focused discussion.'
            })
        elif relevance >= 65:
            feedback.append({
                'icon': '📍',
                'title': 'Relevant Content',
                'description': 'Response includes relevant content with good topical focus.'
            })
        else:
            feedback.append({
                'icon': '❌',
                'title': 'Off-Topic or Unfocused',
                'description': 'Response lacks focus on key concepts. Needs better alignment with question objectives.'
            })

        # Completeness feedback
        if completeness >= 80:
            feedback.append({
                'icon': '📝',
                'title': 'Comprehensive & Detailed',
                'description': 'Thorough response with multiple examples, evidence, and detailed elaboration throughout.'
            })
        elif completeness >= 65:
            feedback.append({
                'icon': '📄',
                'title': 'Adequately Detailed',
                'description': 'Response covers main points with reasonable examples and depth.'
            })
        else:
            feedback.append({
                'icon': '📉',
                'title': 'Insufficient Detail',
                'description': 'Response is too brief. Add more examples, evidence, and comprehensive elaboration.'
            })

        # Clarity feedback
        if clarity >= 85:
            feedback.append({
                'icon': '💡',
                'title': 'Excellent Clarity',
                'description': 'Outstanding structure with professional language, perfect grammar, and exceptional communication.'
            })
        elif clarity >= 70:
            feedback.append({
                'icon': '🔄',
                'title': 'Good Clarity',
                'description': 'Well-organized response with generally clear communication.'
            })
        else:
            feedback.append({
                'icon': '🔀',
                'title': 'Clarity Issues',
                'description': 'Improve sentence structure, reduce filler words, and enhance professional presentation.'
            })

        # Technical depth feedback
        if technical_depth >= 70:
            feedback.append({
                'icon': '⚙️',
                'title': 'Strong Technical Depth',
                'description': 'Response demonstrates solid technical knowledge with proper terminology and concepts.'
            })
        elif technical_depth >= 40:
            feedback.append({
                'icon': '🔧',
                'title': 'Moderate Technical Content',
                'description': 'Response includes some technical elements but could be more detailed.'
            })

        return feedback

evaluator = InterviewEvaluator()

def allowed_file(filename):
    return '.' in filename and filename.rsplit('.', 1)[1].lower() in ALLOWED_EXTENSIONS

# Routes
@app.route('/')
def index():
    return render_template('index.html')

@app.route('/api/evaluate', methods=['POST'])
def evaluate_response():
    """Evaluate a single response"""
    data = request.json

    question = data.get('question', '')
    response = data.get('response', '')
    candidate_name = data.get('candidate_name', 'Anonymous')
    candidate_email = data.get('candidate_email', '')
    position = data.get('position', '')
    accept_threshold = float(data.get('accept_threshold', 75))
    reject_threshold = float(data.get('reject_threshold', 40))
    confidence_weight = int(data.get('confidence_weight', 5))

    if not question or not response:
        return jsonify({'error': 'Question and response are required'}), 400

    # Evaluate
    result = evaluator.evaluate(
        question, response, 
        accept_threshold, reject_threshold, 
        confidence_weight
    )

    # Save to database if email provided
    if candidate_email:
        candidate = Candidate.query.filter_by(email=candidate_email).first()
        if not candidate:
            candidate = Candidate(
                name=candidate_name,
                email=candidate_email,
                position=position
            )
            db.session.add(candidate)
            db.session.commit()

        evaluation = Evaluation(
            candidate_id=candidate.id,
            question=question,
            response=response,
            decision=result['decision'],
            confidence_score=result['confidence'],
            semantic_similarity=result['metrics']['semantic_similarity'],
            relevance_score=result['metrics']['relevance'],
            completeness_score=result['metrics']['completeness'],
            clarity_score=result['metrics']['clarity'],
            explanation=result['explanation'],
            feedback_json=json.dumps(result['feedback']),
            accept_reasons=json.dumps(result['accept_reasons']),
            reject_reasons=json.dumps(result['reject_reasons'])
        )
        db.session.add(evaluation)
        db.session.commit()

        result['evaluation_id'] = evaluation.id
        result['candidate_id'] = candidate.id

    return jsonify(result)

@app.route('/api/upload-excel', methods=['POST'])
def upload_excel():
    """Upload and process Excel file with multiple candidates"""
    if 'file' not in request.files:
        return jsonify({'error': 'No file uploaded'}), 400

    file = request.files['file']

    if file.filename == '':
        return jsonify({'error': 'No file selected'}), 400

    if not allowed_file(file.filename):
        return jsonify({'error': 'Invalid file type. Only Excel files allowed.'}), 400

    try:
        # Read Excel file
        df = pd.read_excel(file)

        # Validate required columns
        required_cols = ['name', 'email', 'position', 'question', 'response']
        if not all(col in df.columns for col in required_cols):
            return jsonify({
                'error': f'Excel must contain columns: {", ".join(required_cols)}'
            }), 400

        # Get parameters
        accept_threshold = float(request.form.get('accept_threshold', 75))
        reject_threshold = float(request.form.get('reject_threshold', 40))
        confidence_weight = int(request.form.get('confidence_weight', 5))

        results = []

        # Process each row
        for idx, row in df.iterrows():
            # Get or create candidate
            candidate = Candidate.query.filter_by(email=row['email']).first()
            if not candidate:
                candidate = Candidate(
                    name=row['name'],
                    email=row['email'],
                    position=row['position']
                )
                db.session.add(candidate)
                db.session.commit()

            # Evaluate
            eval_result = evaluator.evaluate(
                row['question'],
                row['response'],
                accept_threshold,
                reject_threshold,
                confidence_weight
            )

            # Save evaluation
            evaluation = Evaluation(
                candidate_id=candidate.id,
                question=row['question'],
                response=row['response'],
                decision=eval_result['decision'],
                confidence_score=eval_result['confidence'],
                semantic_similarity=eval_result['metrics']['semantic_similarity'],
                relevance_score=eval_result['metrics']['relevance'],
                completeness_score=eval_result['metrics']['completeness'],
                clarity_score=eval_result['metrics']['clarity'],
                explanation=eval_result['explanation'],
                feedback_json=json.dumps(eval_result['feedback']),
                accept_reasons=json.dumps(eval_result['accept_reasons']),
                reject_reasons=json.dumps(eval_result['reject_reasons'])
            )
            db.session.add(evaluation)
            db.session.commit()

            results.append({
                'row': idx + 1,
                'candidate': candidate.name,
                'decision': eval_result['decision'],
                'confidence': eval_result['confidence'],
                'evaluation_id': evaluation.id
            })

        return jsonify({
            'success': True,
            'total_processed': len(results),
            'results': results
        })

    except Exception as e:
        return jsonify({'error': str(e)}), 500

@app.route('/api/candidates', methods=['GET'])
def get_candidates():
    """Get all candidates"""
    candidates = Candidate.query.order_by(Candidate.created_at.desc()).all()
    return jsonify([c.to_dict() for c in candidates])

@app.route('/api/candidates/<int:candidate_id>/evaluations', methods=['GET'])
def get_candidate_evaluations(candidate_id):
    """Get all evaluations for a candidate"""
    evaluations = Evaluation.query.filter_by(candidate_id=candidate_id).order_by(Evaluation.created_at.desc()).all()
    return jsonify([e.to_dict() for e in evaluations])

@app.route('/api/evaluations/<int:evaluation_id>', methods=['GET'])
def get_evaluation(evaluation_id):
    """Get specific evaluation"""
    evaluation = Evaluation.query.get_or_404(evaluation_id)
    return jsonify(evaluation.to_dict())

@app.route('/api/statistics', methods=['GET'])
def get_statistics():
    """Get overall statistics"""
    total_candidates = Candidate.query.count()
    total_evaluations = Evaluation.query.count()
    accepted = Evaluation.query.filter_by(decision='ACCEPT').count()
    rejected = Evaluation.query.filter_by(decision='REJECT').count()
    under_review = Evaluation.query.filter_by(decision='REVIEW').count()

    avg_scores = db.session.query(
        db.func.avg(Evaluation.confidence_score),
        db.func.avg(Evaluation.semantic_similarity),
        db.func.avg(Evaluation.relevance_score),
        db.func.avg(Evaluation.completeness_score),
        db.func.avg(Evaluation.clarity_score)
    ).first()

    return jsonify({
        'total_candidates': total_candidates,
        'total_evaluations': total_evaluations,
        'accepted': accepted,
        'rejected': rejected,
        'under_review': under_review,
        'acceptance_rate': round((accepted / total_evaluations * 100) if total_evaluations > 0 else 0, 2),
        'average_scores': {
            'overall': round(avg_scores[0] or 0, 2),
            'semantic': round(avg_scores[1] or 0, 2),
            'relevance': round(avg_scores[2] or 0, 2),
            'completeness': round(avg_scores[3] or 0, 2),
            'clarity': round(avg_scores[4] or 0, 2)
        }
    })

@app.route('/api/questions', methods=['GET'])
def get_questions():
    """Get all interview questions"""
    questions = Question.query.all()
    return jsonify([q.to_dict() for q in questions])

@app.route('/api/questions', methods=['POST'])
def add_question():
    """Add a new interview question"""
    data = request.json
    question = Question(
        title=data.get('title'),
        text=data.get('text'),
        category=data.get('category'),
        difficulty=data.get('difficulty', 'MEDIUM')
    )
    db.session.add(question)
    db.session.commit()
    return jsonify(question.to_dict()), 201

@app.route('/api/export-results', methods=['GET'])
def export_results():
    """Export all results to Excel"""
    try:
        evaluations = Evaluation.query.join(Candidate).all()

        if not evaluations:
            return jsonify({'error': 'No evaluations to export'}), 400

        data = []
        for eval in evaluations:
            data.append({
                'Candidate Name': eval.candidate.name,
                'Email': eval.candidate.email,
                'Position': eval.candidate.position,
                'Question': eval.question,
                'Response': eval.response,
                'Decision': eval.decision,
                'Confidence Score': eval.confidence_score,
                'Semantic Similarity': eval.semantic_similarity,
                'Relevance': eval.relevance_score,
                'Completeness': eval.completeness_score,
                'Clarity': eval.clarity_score,
                'Explanation': eval.explanation,
                'Evaluated At': eval.created_at.strftime('%Y-%m-%d %H:%M:%S')
            })

        df = pd.DataFrame(data)
        
        # Use absolute path with proper directory
        import tempfile
        temp_dir = tempfile.gettempdir()
        output_path = os.path.join(temp_dir, 'interview_evaluations.xlsx')
        
        df.to_excel(output_path, index=False, engine='openpyxl')

        return send_file(output_path, as_attachment=True, download_name='interview_evaluations.xlsx', mimetype='application/vnd.openxmlformats-officedocument.spreadsheetml.sheet')
    
    except Exception as e:
        print(f"Export error: {str(e)}")
        return jsonify({'error': f'Export failed: {str(e)}'}), 500

# Initialize database
with app.app_context():
    db.create_all()

    # Ensure new columns exist for backward compatibility with older DBs
    try:
        from sqlalchemy import inspect, text

        inspector = inspect(db.engine)
        tables = inspector.get_table_names()

        if 'evaluations' in tables:
            cols = [c['name'] for c in inspector.get_columns('evaluations')]
            with db.engine.connect() as conn:
                if 'accept_reasons' not in cols:
                    try:
                        conn.execute(text("ALTER TABLE evaluations ADD COLUMN accept_reasons TEXT"))
                        print('Added column: accept_reasons')
                    except Exception as ex:
                        print('Could not add accept_reasons column:', ex)
                if 'reject_reasons' not in cols:
                    try:
                        conn.execute(text("ALTER TABLE evaluations ADD COLUMN reject_reasons TEXT"))
                        print('Added column: reject_reasons')
                    except Exception as ex:
                        print('Could not add reject_reasons column:', ex)
        else:
            print('Evaluations table not present yet; tables:', tables)

        print("Database initialized successfully! (migrated missing columns if needed)")
    except Exception as e:
        # If migration fails, at least print warning and continue
        print("Warning: DB migration check failed:", str(e))

if __name__ == '__main__':
    import os
    port = int(os.environ.get('PORT', 8000))
    app.run(debug=False, host='0.0.0.0', port=port)
