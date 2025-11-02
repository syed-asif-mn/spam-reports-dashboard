# Test Suite and Setup Instructions

## Setup Instructions

### Starting the API Server

1. First, install all requirements:
```bash
pip install -r app/requirements.txt
```

2. Apply database migrations:
```bash
python app/manage.py migrate
```

4. Start the development server:
```bash
python app/manage.py runserver
```

The API will be available at `http://localhost:8000`

The swagger API will be available at `http://127.0.0.1:8000/api/swagger/`

### Starting the Dashboard

The dashboard is accessible at `http://localhost:8000/dashboard` after starting the server.

## API Test Suite

### Authentication Tests

#### Register User
```bash
curl -X POST http://localhost:8000/api/user/signup/ \
-H "Content-Type: application/json" \
-d '{
  "first_name": "John",
  "last_name": "Doe",
  "phone_number": "1234567890",
  "email": "john@example.com",
  "password": "securepass123"
}'
```

### Expected response:
```json
{
  "user": {
    "id": "<uuid>",
    "first_name": "John",
    "last_name": "Doe",
    "full_name": "John Doe",
    "email": "john@example.com",
    "phone_number": "1234567890"
  },
  "access_token": "<access_token>",
  "refresh_token": "<refresh_token>"
}
```

#### Login User
```bash
curl -X POST http://localhost:8000/api/user/login/ \
-H "Content-Type: application/json" \
-d '{
  "phone_number": "1234567890",
  "password": "securepass123"
}'
```

Expected response:
```json
{
  "user": {
    "id": "<uuid>",
    "first_name": "John",
    "last_name": "Doe",
    "full_name": "John Doe",
    "email": "john@example.com",
    "phone_number": "1234567890"
  },
  "access_token": "<access_token>",
  "refresh_token": "<refresh_token>"
}
```

### Contact Management Tests

#### Create Contact
```bash
curl -X POST http://localhost:8000/api/contact/ \
-H "Authorization: Bearer your.jwt.token" \
-H "Content-Type: application/json" \
-d '{
  "first_name": "John Doe",
  "phone_number": "1234567890",
  "email": "john@example.com",
  "address": "123 Main St"
}'
```

Expected response:
```json
{
  "id": "<uuid>",
  "first_name": "John",
  "last_name": "Doe",
  "full_name": "John Doe",
  "spammed_by_count": 0,
  "phone_number": "1234567890"
}
```

### Spam Record Tests

#### Report spam
```bash
curl -X POST http://localhost:8000/api/spam/ \
-H "Authorization: Bearer your.jwt.token" \
-H "Content-Type: application/json" \
-d '{
    "phone_number": "1234567899",
    "spam_type": "PHISHING",
    "description": "Attempted phishing via email",
    "date_occurred": "2025-10-26",
    "amount_lost": 0
}'
```

### Search Tests

#### Search Contacts
```bash
curl -X GET "http://localhost:8000/api/search/?q=john&type=contact" \
-H "Authorization: Bearer your.jwt.token"
```

Expected response:
```json
{
  "results": [
    {
      "id": 21786730909203377,
      "name": "John Doe",
      "is_registered": true,
      "spammed_by_count": 0,
      "phone_number": "1234567890"
    }
  ],
  "total": 2,
  "page": 1,
  "page_size": 10,
  "total_pages": 1
}
```

### Interaction API Tests

#### Create Interaction
```bash
# Record a call
curl -X POST http://localhost:8000/api/interactions/ \
-H "Authorization: Bearer your.jwt.token" \
-H "Content-Type: application/json" \
-d '{
    "receiver_phone": "0987654321",
    "type": "CALL",
    "duration": 120
}'

# Record a message
curl -X POST http://localhost:8000/api/interactions/ \
-H "Authorization: Bearer your.jwt.token" \
-H "Content-Type: application/json" \
-d '{
    "receiver_phone": "0987654321",
    "type": "MESSAGE",
    "message_content": "Hello!"
}'
```

Expected response:
```json
{
    "id": "uuid",
    "initiator": {
        "id": "uuid",
        "name": "John Doe",
        "phone_number": "1234567890"
    },
    "receiver_phone": "0987654321",
    "receiver_user": {
        "id": "uuid",
        "name": "Jane Smith",
        "phone_number": "0987654321"
    },
    "type": "CALL",
    "duration": 120,
    "created_at": "2025-10-26T14:30:00Z"
}
```

#### Get Recent Interactions
```bash
# Get all recent interactions
curl -X GET http://localhost:8000/api/interactions/recent/ \
-H "Authorization: Bearer your.jwt.token"

# Filter by type and page
curl -X GET "http://localhost:8000/api/interactions/recent/?type=CALL&page=1&page_size=10" \
-H "Authorization: Bearer your.jwt.token"
```

Expected response:
```json
{
    "results": [{
        "id": "uuid",
        "initiator": {
            "id": "uuid",
            "name": "John Doe",
            "phone_number": "1234567890"
        },
        "receiver_phone": "0987654321",
        "receiver_user": {
            "id": "uuid",
            "name": "Jane Smith",
            "phone_number": "0987654321"
        },
        "type": "CALL",
        "duration": 120,
        "created_at": "2025-10-26T14:30:00Z"
    }],
    "total": 50,
    "pages": 5,
    "current_page": 1
}
```

#### Get Top Contacts
```bash
# Get top 10 contacts for last 30 days
curl -X GET http://localhost:8000/api/interactions/top-contacts/ \
-H "Authorization: Bearer your.jwt.token"

# Customize limit and time period
curl -X GET "http://localhost:8000/api/interactions/top-contacts/?limit=5&days=7" \
-H "Authorization: Bearer your.jwt.token"
```

Expected response:
```json
[
    {
        "phone_number": "0987654321",
        "contact_name": "Jane Smith",
        "is_registered": true,
        "total_interactions": 50,
        "last_interaction": "2025-10-26T14:30:00Z",
        "interaction_types": {
            "calls": 30,
            "messages": 15,
            "spam_reports": 5
        }
    }
]
```

#### Get Spam Report Statistics
```bash
# Get all spam reports
curl -X GET http://localhost:8000/api/interactions/spam-stats/ \
-H "Authorization: Bearer your.jwt.token"

# Filter by phone number and minimum reports
curl -X GET "http://localhost:8000/api/interactions/spam-stats/?phone_number=1234567890&min_reports=3&days=30" \
-H "Authorization: Bearer your.jwt.token"
```

Expected response:
```json
[
    {
        "phone_number": "1234567890",
        "total_reports": 5,
        "first_reported_at": "2025-09-26T10:00:00Z",
        "last_reported_at": "2025-10-26T14:30:00Z",
        "unique_reporters": 3,
        "is_registered_user": true,
        "reported_by_names": ["John", "Jane", "Alice"]
    }
]
```

#### Get Interaction Statistics
```bash
# Get stats for last 30 days
curl -X GET http://localhost:8000/api/interactions/stats/ \
-H "Authorization: Bearer your.jwt.token"

# Get stats for custom time period
curl -X GET "http://localhost:8000/api/interactions/stats/?days=7" \
-H "Authorization: Bearer your.jwt.token"
```

Expected response:
```json
{
    "total_calls": 100,
    "total_messages": 50,
    "total_spam_reports": 5,
    "average_call_duration": 180,
    "total_unique_contacts": 25,
    "interactions_by_type": {
        "CALL": 100,
        "MESSAGE": 50,
        "SPAM_REPORT": 5
    },
    "interactions_by_hour": {
        "09": 15,
        "10": 20,
        "11": 25,
        "12": 30,
        "13": 20,
        "14": 15,
        "15": 10
    },
    "top_contacts": [
        {
            "receiver_phone": "1234567890",
            "interaction_count": 50
        }
    ]
}
```