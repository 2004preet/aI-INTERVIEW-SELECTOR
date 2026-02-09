#!/usr/bin/env python3
"""
Sample Data Generator - Adds test data to the database for testing
"""

from app import app, db, Candidate, Evaluation
import json
from datetime import datetime

# Sample data
SAMPLE_CANDIDATES = [
    {
        'name': 'John Doe',
        'email': 'john.doe@example.com',
        'position': 'Senior Software Engineer'
    },
    {
        'name': 'Jane Smith',
        'email': 'jane.smith@example.com',
        'position': 'Product Manager'
    },
    {
        'name': 'Bob Johnson',
        'email': 'bob.johnson@example.com',
        'position': 'Data Scientist'
    },
    {
        'name': 'Alice Williams',
        'email': 'alice.williams@example.com',
        'position': 'UX Designer'
    }
]

SAMPLE_EVALUATIONS = [
    {
        'candidate_idx': 0,
        'question': 'What is your experience with Python?',
        'response': 'I have 5 years of professional Python experience working with Django, Flask, and FastAPI frameworks. I\'ve built several production microservices and have strong knowledge of OOP, design patterns, and best practices.',
        'decision': 'ACCEPT',
        'confidence_score': 92.5,
        'semantic_similarity': 88.5,
        'relevance_score': 94.2,
        'completeness_score': 89.3,
        'clarity_score': 91.7,
        'explanation': 'Excellent response demonstrating deep technical knowledge and relevant experience.',
        'accept_reasons': ['Strong technical background', 'Relevant frameworks mentioned', 'Professional experience demonstrated'],
        'reject_reasons': []
    },
    {
        'candidate_idx': 0,
        'question': 'Describe your experience with distributed systems.',
        'response': 'I have worked with AWS services including Lambda, RDS, and DynamoDB. I\'ve also implemented message queues with RabbitMQ and have experience with Kubernetes for container orchestration.',
        'decision': 'ACCEPT',
        'confidence_score': 88.3,
        'semantic_similarity': 85.2,
        'relevance_score': 90.1,
        'completeness_score': 87.5,
        'clarity_score': 89.2,
        'explanation': 'Good understanding of distributed systems with practical cloud experience.',
        'accept_reasons': ['Cloud experience demonstrated', 'Container orchestration knowledge', 'Message queue experience'],
        'reject_reasons': []
    },
    {
        'candidate_idx': 1,
        'question': 'What is your approach to product management?',
        'response': 'I follow a data-driven approach focusing on user research and market analysis. I prioritize features based on impact and effort, maintain a clear roadmap, and regularly gather user feedback.',
        'decision': 'ACCEPT',
        'confidence_score': 85.7,
        'semantic_similarity': 83.1,
        'relevance_score': 86.9,
        'completeness_score': 84.2,
        'clarity_score': 87.5,
        'explanation': 'Demonstrates solid PM fundamentals with user-centric approach.',
        'accept_reasons': ['Data-driven mindset', 'User focus', 'Strategic thinking'],
        'reject_reasons': []
    },
    {
        'candidate_idx': 2,
        'question': 'Tell me about your machine learning projects.',
        'response': 'I have experience with scikit-learn, TensorFlow, and PyTorch. I\'ve built recommendation systems, worked on NLP projects, and created predictive models for time series data.',
        'decision': 'ACCEPT',
        'confidence_score': 87.2,
        'semantic_similarity': 86.5,
        'relevance_score': 88.3,
        'completeness_score': 85.9,
        'clarity_score': 88.1,
        'explanation': 'Good technical ML knowledge with diverse project experience.',
        'accept_reasons': ['Multiple ML frameworks', 'Various project types', 'Strong technical knowledge'],
        'reject_reasons': []
    },
    {
        'candidate_idx': 3,
        'question': 'Describe your UX design process.',
        'response': 'I start with user research and personas, create wireframes and prototypes, conduct user testing, and iterate based on feedback. I use tools like Figma for design and test designs with real users.',
        'decision': 'ACCEPT',
        'confidence_score': 84.5,
        'semantic_similarity': 82.7,
        'relevance_score': 85.1,
        'completeness_score': 83.6,
        'clarity_score': 86.2,
        'explanation': 'Demonstrates structured UX design methodology with user-centered approach.',
        'accept_reasons': ['User research focused', 'Iterative approach', 'Tools proficiency'],
        'reject_reasons': []
    },
    {
        'candidate_idx': 1,
        'question': 'How do you handle conflicting stakeholder requirements?',
        'response': 'I focus on understanding each stakeholder\'s underlying needs and constraints. Then I work on finding solutions that address common goals while making data-driven trade-offs.',
        'decision': 'REVIEW',
        'confidence_score': 72.3,
        'semantic_similarity': 70.1,
        'relevance_score': 74.5,
        'completeness_score': 70.2,
        'clarity_score': 72.8,
        'explanation': 'Response covers key points but could provide more specific examples.',
        'accept_reasons': ['Problem-solving approach demonstrated'],
        'reject_reasons': ['Lacks specific examples', 'Could be more detailed']
    }
]

def add_sample_data():
    """Add sample data to database"""
    with app.app_context():
        try:
            # Clear existing data (optional - comment out to keep existing data)
            # Evaluation.query.delete()
            # Candidate.query.delete()
            # db.session.commit()
            
            print("Adding sample candidates...")
            candidates = []
            for cand_data in SAMPLE_CANDIDATES:
                # Check if candidate already exists
                existing = Candidate.query.filter_by(email=cand_data['email']).first()
                if existing:
                    print(f"  ℹ️  Candidate '{cand_data['name']}' already exists")
                    candidates.append(existing)
                else:
                    candidate = Candidate(
                        name=cand_data['name'],
                        email=cand_data['email'],
                        position=cand_data['position']
                    )
                    db.session.add(candidate)
                    db.session.commit()
                    print(f"  ✅ Added candidate: {cand_data['name']}")
                    candidates.append(candidate)
            
            print("\nAdding sample evaluations...")
            for eval_data in SAMPLE_EVALUATIONS:
                candidate = candidates[eval_data['candidate_idx']]
                
                # Check if evaluation already exists (by question + candidate)
                existing = Evaluation.query.filter_by(
                    candidate_id=candidate.id,
                    question=eval_data['question']
                ).first()
                
                if existing:
                    print(f"  ℹ️  Evaluation for '{candidate.name}' on '{eval_data['question'][:40]}...' already exists")
                else:
                    evaluation = Evaluation(
                        candidate_id=candidate.id,
                        question=eval_data['question'],
                        response=eval_data['response'],
                        decision=eval_data['decision'],
                        confidence_score=eval_data['confidence_score'],
                        semantic_similarity=eval_data['semantic_similarity'],
                        relevance_score=eval_data['relevance_score'],
                        completeness_score=eval_data['completeness_score'],
                        clarity_score=eval_data['clarity_score'],
                        explanation=eval_data['explanation'],
                        feedback_json=json.dumps([]),
                        accept_reasons=json.dumps(eval_data['accept_reasons']),
                        reject_reasons=json.dumps(eval_data['reject_reasons'])
                    )
                    db.session.add(evaluation)
                    db.session.commit()
                    print(f"  ✅ Added evaluation for {candidate.name}")
            
            print("\n" + "="*60)
            print("✅ Sample data added successfully!")
            print("="*60)
            print(f"\nTotal candidates: {Candidate.query.count()}")
            print(f"Total evaluations: {Evaluation.query.count()}")
            print("\nYou can now test the export endpoint:")
            print("  curl http://localhost:8000/api/export-results -o results.xlsx")
            print("="*60 + "\n")
            
        except Exception as e:
            print(f"❌ Error adding sample data: {str(e)}")
            db.session.rollback()

if __name__ == '__main__':
    add_sample_data()
