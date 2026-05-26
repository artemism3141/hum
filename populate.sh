#!/bin/bash

BASE_URL="http://localhost:8000"

#-- Users

curl -s -X POST "$BASE_URL/admin/users" \
  -H "Content-Type: application/json" \
  -d '{"username": "Artémis"}'

curl -s -X POST "$BASE_URL/admin/users" \
  -H "Content-Type: application/json" \
  -d '{"username": "Jack"}'

curl -s -X POST "$BASE_URL/admin/users" \
  -H "Content-Type: application/json" \
  -d '{"username": "Tata"}'

curl -s -X POST "$BASE_URL/admin/users" \
  -H "Content-Type: application/json" \
  -d '{"username": "Tutu"}'

curl -s -X POST "$BASE_URL/admin/users" \
  -H "Content-Type: application/json" \
  -d '{"username": "Paul"}'

curl -s -X POST "$BASE_URL/admin/users" \
  -H "Content-Type: application/json" \
  -d '{"username": "Jacques"}'

#-- Teams

curl -s -X POST "$BASE_URL/admin/teams" \
  -H "Content-Type: application/json" \
  -d '{"name": "5555"}'

curl -s -X POST "$BASE_URL/admin/teams" \
  -H "Content-Type: application/json" \
  -d '{"name": "Blackpearl"}'

#-- Assign Users to Teams

# Artémis (user_id=1) → 5555 (team_id=1)
curl -s -X POST "$BASE_URL/admin/users/1/team" \
  -H "Content-Type: application/json" \
  -d '{"team_id": 1}'

# Tutu (user_id=4) → 5555 (team_id=1)
curl -s -X POST "$BASE_URL/admin/users/4/team" \
  -H "Content-Type: application/json" \
  -d '{"team_id": 1}'

# Jack (user_id=2) → Blackpearl (team_id=2)
curl -s -X POST "$BASE_URL/admin/users/2/team" \
  -H "Content-Type: application/json" \
  -d '{"team_id": 2}'

#-- Templates

curl -s -X POST "$BASE_URL/admin/templates" \
  -H "Content-Type: application/json" \
  -d '{"title": "Analyse.AI", "repo_url": "http://gitlab.bnp/Analyse.AI", "training": true}'

curl -s -X POST "$BASE_URL/admin/templates" \
  -H "Content-Type: application/json" \
  -d '{"title": "Yoda", "repo_url": "http://gitlab.bnp/Yoda", "training": true}'

curl -s -X POST "$BASE_URL/admin/templates" \
  -H "Content-Type: application/json" \
  -d '{"title": "Granting", "repo_url": "http://gitlab.bnp/Granting", "training": false}'

#-- Questions

curl -s -X POST "$BASE_URL/admin/questions" \
  -H "Content-Type: application/json" \
  -d '{
    "template_id": 1,
    "points": 5,
    "body": "What'\''s the entrypoint of the project ?",
    "grading_prompt": "Machin machin beep boop"
  }'
