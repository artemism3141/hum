#!/bin/bash

# =============================================================================
# Hackathon Mock Data — simulates a running hackathon
# Assumes IDs are auto-incremented starting at 1.
# Adjust BASE_URL before running.
# =============================================================================

BASE_URL="http://your-api-host"

#-- Hackathon Info

curl -s -X PUT "$BASE_URL/admin/hackathon" \
  -H "Content-Type: application/json" \
  -d '{
    "timezone": "Europe/Paris",
    "start_time": "2025-06-10T09:00:00",
    "end_time": "2025-06-10T18:00:00",
    "score_max": 100
  }'

#-- Users
# user_id=1  alice
# user_id=2  bob
# user_id=3  carol
# user_id=4  dave
# user_id=5  eve
# user_id=6  frank
# user_id=7  grace
# user_id=8  henry
# user_id=9  ivan
# user_id=10 julia

curl -s -X POST "$BASE_URL/admin/users" \
  -H "Content-Type: application/json" \
  -d '{"username": "alice"}'

curl -s -X POST "$BASE_URL/admin/users" \
  -H "Content-Type: application/json" \
  -d '{"username": "bob"}'

curl -s -X POST "$BASE_URL/admin/users" \
  -H "Content-Type: application/json" \
  -d '{"username": "carol"}'

curl -s -X POST "$BASE_URL/admin/users" \
  -H "Content-Type: application/json" \
  -d '{"username": "dave"}'

curl -s -X POST "$BASE_URL/admin/users" \
  -H "Content-Type: application/json" \
  -d '{"username": "eve"}'

curl -s -X POST "$BASE_URL/admin/users" \
  -H "Content-Type: application/json" \
  -d '{"username": "frank"}'

curl -s -X POST "$BASE_URL/admin/users" \
  -H "Content-Type: application/json" \
  -d '{"username": "grace"}'

curl -s -X POST "$BASE_URL/admin/users" \
  -H "Content-Type: application/json" \
  -d '{"username": "henry"}'

curl -s -X POST "$BASE_URL/admin/users" \
  -H "Content-Type: application/json" \
  -d '{"username": "ivan"}'

curl -s -X POST "$BASE_URL/admin/users" \
  -H "Content-Type: application/json" \
  -d '{"username": "julia"}'

#-- Teams
# team_id=1  NeuralNinjas
# team_id=2  ByteBrigade
# team_id=3  DataDragons

curl -s -X POST "$BASE_URL/admin/teams" \
  -H "Content-Type: application/json" \
  -d '{"name": "NeuralNinjas"}'

curl -s -X POST "$BASE_URL/admin/teams" \
  -H "Content-Type: application/json" \
  -d '{"name": "ByteBrigade"}'

curl -s -X POST "$BASE_URL/admin/teams" \
  -H "Content-Type: application/json" \
  -d '{"name": "DataDragons"}'

#-- Assign Users to Teams
# NeuralNinjas (team_id=1): alice, bob, carol, dave
# ByteBrigade  (team_id=2): eve, frank, grace
# DataDragons  (team_id=3): henry, ivan, julia

curl -s -X POST "$BASE_URL/admin/users/1/team" \
  -H "Content-Type: application/json" \
  -d '{"team_id": 1}'

curl -s -X POST "$BASE_URL/admin/users/2/team" \
  -H "Content-Type: application/json" \
  -d '{"team_id": 1}'

curl -s -X POST "$BASE_URL/admin/users/3/team" \
  -H "Content-Type: application/json" \
  -d '{"team_id": 1}'

curl -s -X POST "$BASE_URL/admin/users/4/team" \
  -H "Content-Type: application/json" \
  -d '{"team_id": 1}'

curl -s -X POST "$BASE_URL/admin/users/5/team" \
  -H "Content-Type: application/json" \
  -d '{"team_id": 2}'

curl -s -X POST "$BASE_URL/admin/users/6/team" \
  -H "Content-Type: application/json" \
  -d '{"team_id": 2}'

curl -s -X POST "$BASE_URL/admin/users/7/team" \
  -H "Content-Type: application/json" \
  -d '{"team_id": 2}'

curl -s -X POST "$BASE_URL/admin/users/8/team" \
  -H "Content-Type: application/json" \
  -d '{"team_id": 3}'

curl -s -X POST "$BASE_URL/admin/users/9/team" \
  -H "Content-Type: application/json" \
  -d '{"team_id": 3}'

curl -s -X POST "$BASE_URL/admin/users/10/team" \
  -H "Content-Type: application/json" \
  -d '{"team_id": 3}'

#-- Templates
# template_id=1  SentinelAI   (training=true  — warmup)
# template_id=2  FraudRadar   (training=false — real challenge)
# template_id=3  EcoPredict   (training=false — real challenge)

curl -s -X POST "$BASE_URL/admin/templates" \
  -H "Content-Type: application/json" \
  -d '{"title": "SentinelAI", "repo_url": "http://gitlab.bnp/SentinelAI", "training": true}'

curl -s -X POST "$BASE_URL/admin/templates" \
  -H "Content-Type: application/json" \
  -d '{"title": "FraudRadar", "repo_url": "http://gitlab.bnp/FraudRadar", "training": false}'

curl -s -X POST "$BASE_URL/admin/templates" \
  -H "Content-Type: application/json" \
  -d '{"title": "EcoPredict", "repo_url": "http://gitlab.bnp/EcoPredict", "training": false}'

#-- Questions

# SentinelAI (template_id=1) — training warmup, 2 questions
curl -s -X POST "$BASE_URL/admin/questions" \
  -H "Content-Type: application/json" \
  -d '{
    "template_id": 1,
    "points": 5,
    "body": "What is the main entry point of the project?",
    "grading_prompt": "Expect a filename like main.py or app.py at the repo root."
  }'

curl -s -X POST "$BASE_URL/admin/questions" \
  -H "Content-Type: application/json" \
  -d '{
    "template_id": 1,
    "points": 5,
    "body": "Which Python version is required?",
    "grading_prompt": "Should mention Python 3.10 or above based on pyproject.toml."
  }'

# FraudRadar (template_id=2) — real challenge, 3 questions
curl -s -X POST "$BASE_URL/admin/questions" \
  -H "Content-Type: application/json" \
  -d '{
    "template_id": 2,
    "points": 20,
    "body": "What feature has the highest importance in the fraud detection model?",
    "grading_prompt": "Award full points for transaction_amount or merchant_category with a justification. Partial credit for other top-3 features."
  }'

curl -s -X POST "$BASE_URL/admin/questions" \
  -H "Content-Type: application/json" \
  -d '{
    "template_id": 2,
    "points": 15,
    "body": "What is the model precision on the test set?",
    "grading_prompt": "Accept values between 0.88 and 0.95. Deduct points if no evidence file is provided."
  }'

curl -s -X POST "$BASE_URL/admin/questions" \
  -H "Content-Type: application/json" \
  -d '{
    "template_id": 2,
    "points": 15,
    "body": "How does the agent handle class imbalance?",
    "grading_prompt": "Look for SMOTE, class weights, or undersampling. Award full points for a clear explanation with code reference."
  }'

# EcoPredict (template_id=3) — real challenge, 3 questions
curl -s -X POST "$BASE_URL/admin/questions" \
  -H "Content-Type: application/json" \
  -d '{
    "template_id": 3,
    "points": 20,
    "body": "What data sources does the agent use to make its predictions?",
    "grading_prompt": "Should cite at least two external sources (weather API, energy grid data, etc.)."
  }'

curl -s -X POST "$BASE_URL/admin/questions" \
  -H "Content-Type: application/json" \
  -d '{
    "template_id": 3,
    "points": 20,
    "body": "What is the RMSE of the model on the validation set?",
    "grading_prompt": "Accept values below 4.5 kWh. Require execution evidence."
  }'

curl -s -X POST "$BASE_URL/admin/questions" \
  -H "Content-Type: application/json" \
  -d '{
    "template_id": 3,
    "points": 10,
    "body": "Does the agent expose a REST endpoint for real-time prediction? If so, what is the route?",
    "grading_prompt": "Award full points for a valid route like /predict with a JSON payload example."
  }'

#-- Submissions (via user endpoints, using x-user-id header)
# Each team submits against the real templates.
# Submission IDs are UUIDs returned by the API — placeholders used below.
# Replace SUB_* with actual UUIDs from the POST /user/submit responses.

# NeuralNinjas — alice (user_id=1) submits for FraudRadar
curl -s -X POST "$BASE_URL/user/submit" \
  -H "Content-Type: application/json" \
  -H "x-user-id: 1" \
  -d '{"agent_url": "http://agents.internal/neuralninjas/fraudradar", "comment": "First submission, baseline model"}'

# NeuralNinjas — alice (user_id=1) submits for EcoPredict
curl -s -X POST "$BASE_URL/user/submit" \
  -H "Content-Type: application/json" \
  -H "x-user-id: 1" \
  -d '{"agent_url": "http://agents.internal/neuralninjas/ecopredict", "comment": "Gradient boosting approach"}'

# ByteBrigade — eve (user_id=5) submits for FraudRadar
curl -s -X POST "$BASE_URL/user/submit" \
  -H "Content-Type: application/json" \
  -H "x-user-id: 5" \
  -d '{"agent_url": "http://agents.internal/bytebrigade/fraudradar", "comment": "Neural net v1"}'

# ByteBrigade — eve (user_id=5) re-submits FraudRadar after tuning
curl -s -X POST "$BASE_URL/user/submit" \
  -H "Content-Type: application/json" \
  -H "x-user-id: 5" \
  -d '{"agent_url": "http://agents.internal/bytebrigade/fraudradar-v2", "comment": "Added SMOTE, tuned threshold"}'

# DataDragons — henry (user_id=8) submits for EcoPredict
curl -s -X POST "$BASE_URL/user/submit" \
  -H "Content-Type: application/json" \
  -H "x-user-id: 8" \
  -d '{"agent_url": "http://agents.internal/datadragons/ecopredict", "comment": "LSTM time-series model"}'

#-- Answers
# Replace SUB_NN_FRAUD, SUB_BB_FRAUD_V2, SUB_DD_ECO with real submission IDs.
# question IDs: training q1=1,q2=2 | FraudRadar q3=3,q4=4,q5=5 | EcoPredict q6=6,q7=7,q8=8
# Each answer payload is written to a temp file and uploaded as a multipart file.

# NeuralNinjas answers for FraudRadar (submission SUB_NN_FRAUD)
cat > /tmp/answers_nn_fraud.json << 'EOF'
[
  {
    "question": 3,
    "answer": "The most important feature is transaction_amount, followed by merchant_category and time_since_last_tx. This was determined via SHAP values.",
    "confidence": "high",
    "evidence": ["files", "execution"]
  },
  {
    "question": 4,
    "answer": "Precision on test set is 0.91.",
    "confidence": "high",
    "evidence": ["execution"]
  },
  {
    "question": 5,
    "answer": "We used class_weight=balanced in sklearn and oversampled the minority class with SMOTE at a 1:3 ratio.",
    "confidence": "medium",
    "evidence": ["files"]
  }
]
EOF
curl -s -X POST "$BASE_URL/user/answer/SUB_NN_FRAUD" \
  -F "file=@/tmp/answers_nn_fraud.json;type=application/json"

# ByteBrigade answers for FraudRadar v2 (submission SUB_BB_FRAUD_V2)
cat > /tmp/answers_bb_fraud.json << 'EOF'
[
  {
    "question": 3,
    "answer": "merchant_category has the highest importance according to our permutation importance analysis.",
    "confidence": "medium",
    "evidence": ["files"]
  },
  {
    "question": 4,
    "answer": "0.89 precision on held-out test set.",
    "confidence": "high",
    "evidence": ["execution"]
  },
  {
    "question": 5,
    "answer": "We applied SMOTE with k=5 neighbors and tuned the decision threshold to 0.35 to improve recall.",
    "confidence": "high",
    "evidence": ["files", "execution"]
  }
]
EOF
curl -s -X POST "$BASE_URL/user/answer/SUB_BB_FRAUD_V2" \
  -F "file=@/tmp/answers_bb_fraud.json;type=application/json"

# DataDragons answers for EcoPredict (submission SUB_DD_ECO)
cat > /tmp/answers_dd_eco.json << 'EOF'
[
  {
    "question": 6,
    "answer": "We use Open-Meteo weather API and the RTE energy grid open data feed as primary sources.",
    "confidence": "high",
    "evidence": ["files"]
  },
  {
    "question": 7,
    "answer": "RMSE on validation is 3.87 kWh.",
    "confidence": "high",
    "evidence": ["execution"]
  },
  {
    "question": 8,
    "answer": "Yes, the agent exposes POST /predict accepting {region, horizon_hours} and returning forecasted consumption in kWh.",
    "confidence": "high",
    "evidence": ["files", "execution"]
  }
]
EOF
curl -s -X POST "$BASE_URL/user/answer/SUB_DD_ECO" \
  -F "file=@/tmp/answers_dd_eco.json;type=application/json"

#-- Bonuses
# Admin awards bonus points for standout achievements

# NeuralNinjas — best documentation
curl -s -X POST "$BASE_URL/admin/bonuses" \
  -H "Content-Type: application/json" \
  -d '{
    "team_id": 1,
    "points": 10,
    "title": "Best Documentation",
    "body": "NeuralNinjas produced an exceptionally clear README and architecture diagram.",
    "answer": "Awarded by jury after code review."
  }'

# ByteBrigade — fastest first valid submission
curl -s -X POST "$BASE_URL/admin/bonuses" \
  -H "Content-Type: application/json" \
  -d '{
    "team_id": 2,
    "points": 5,
    "title": "Speed Bonus",
    "body": "ByteBrigade was the first team to submit a valid agent.",
    "answer": "Awarded automatically at 10:42."
  }'

# DataDragons — most creative approach
curl -s -X POST "$BASE_URL/admin/bonuses" \
  -H "Content-Type: application/json" \
  -d '{
    "team_id": 3,
    "points": 8,
    "title": "Most Creative Solution",
    "body": "DataDragons used an LSTM with attention for time-series forecasting, a novel approach for this challenge.",
    "answer": "Awarded by jury vote."
  }'