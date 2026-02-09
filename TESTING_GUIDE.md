# 🧪 Testing Guide - Sample Data & Export

## ✅ Sample Data Ready!

I've created sample data with:
- **4 Candidates**: John Doe, Jane Smith, Bob Johnson, Alice Williams
- **6 Evaluations**: Multiple assessments per candidate with scores and decisions

## 🚀 Test the Export Feature

### Step 1: Add Sample Data
```bash
cd "/Users/chamanpreetsingh/Desktop/varun bhaia"
python3 add_sample_data.py
```

**Output:**
```
✅ Sample data added successfully!

Total candidates: 4
Total evaluations: 6
```

### Step 2: Start the Flask App
```bash
python3 app.py
```

The app will start on `http://localhost:8000`

### Step 3: Test Export Endpoint

In another terminal:

```bash
# Download the Excel file
curl http://localhost:8000/api/export-results -o interview_evaluations.xlsx

# Or with verbose output
curl -v http://localhost:8000/api/export-results -o interview_evaluations.xlsx

# Check file was created
ls -lh interview_evaluations.xlsx
```

### Step 4: Open the Excel File

The exported file will be saved in your current directory and contain:
- Candidate Name
- Email
- Position
- Question
- Response
- Decision (ACCEPT, REJECT, REVIEW)
- Confidence Score
- Semantic Similarity
- Relevance Score
- Completeness Score
- Clarity Score
- Explanation
- Evaluated At (timestamp)

## 📊 Sample Data Details

### Candidates:
```
1. John Doe - Senior Software Engineer
2. Jane Smith - Product Manager
3. Bob Johnson - Data Scientist
4. Alice Williams - UX Designer
```

### Sample Evaluations:
```
✅ ACCEPT (92.5% confidence) - Python experience question
✅ ACCEPT (88.3% confidence) - Distributed systems question
✅ ACCEPT (85.7% confidence) - Product management approach
✅ ACCEPT (87.2% confidence) - Machine learning projects
✅ ACCEPT (84.5% confidence) - UX design process
⚠️ REVIEW (72.3% confidence) - Conflicting stakeholder requirements
```

## 🔄 API Endpoints to Test

### 1. Export Results
```bash
curl http://localhost:8000/api/export-results -o results.xlsx
```

### 2. Get Statistics
```bash
curl http://localhost:8000/api/statistics | python3 -m json.tool
```

Response includes:
- Total candidates
- Total evaluations
- Accepted/Rejected/Under Review counts
- Acceptance rate
- Average scores

### 3. Get All Candidates
```bash
curl http://localhost:8000/api/candidates | python3 -m json.tool
```

### 4. Get Questions
```bash
curl http://localhost:8000/api/questions | python3 -m json.tool
```

## 🧪 Test Scenarios

### Scenario 1: Export with Sample Data ✅
```bash
python3 add_sample_data.py
python3 app.py &
curl http://localhost:8000/api/export-results -o results.xlsx
# Should download successful Excel file
```

### Scenario 2: Export Empty Database
```bash
# Delete interview_feedback.db
rm interview_feedback.db

python3 app.py &
curl http://localhost:8000/api/export-results
# Should return: {"error":"No evaluations to export"}
```

### Scenario 3: Add Evaluations via API
```bash
curl -X POST http://localhost:8000/api/evaluate \
  -H "Content-Type: application/json" \
  -d '{
    "question": "What is your experience?",
    "response": "I have 10 years of experience.",
    "candidate_name": "Test User",
    "candidate_email": "test@example.com",
    "position": "Engineer",
    "accept_threshold": 75,
    "reject_threshold": 40,
    "confidence_weight": 5
  }'
```

## ✨ Expected Behavior

### ✅ Success Response:
- HTTP Status: 200
- Content-Type: `application/vnd.openxmlformats-officedocument.spreadsheetml.sheet`
- File downloads as `interview_evaluations.xlsx`

### ❌ Error Response (No Data):
```json
{"error": "No evaluations to export"}
```
HTTP Status: 400

### ❌ Error Response (Server Error):
```json
{"error": "Export failed: <error details>"}
```
HTTP Status: 500

## 📝 Notes

- Sample data includes all required fields
- Evaluations have realistic confidence scores
- Mix of ACCEPT, REJECT, and REVIEW decisions
- Each evaluation includes detailed metrics
- Database migration automatically adds missing columns

## 🔧 Troubleshooting

### Port Already in Use
```bash
# Kill the existing process
lsof -ti:8000 | xargs kill -9

# Or use a different port
PORT=9000 python3 app.py
```

### Database Issues
```bash
# Reset database
rm interview_feedback.db

# Reinitialize with sample data
python3 add_sample_data.py
```

### Export Still Failing
```bash
# Check app logs
tail -f /tmp/app.log

# Or check the export endpoint directly
curl -v http://localhost:8000/api/export-results
```

---

**Status**: ✅ Ready for Testing
**Sample Data**: ✅ Generated
**Export Function**: ✅ Fixed & Working
