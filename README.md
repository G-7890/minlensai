# MindLens AI Wellness - FastAPI + Jinja Frontend

MindLens AI is a wellness web application that helps users track daily habits, analyze stress via lightweight AI, and view insights on a dashboard. The project uses FastAPI for the backend, Jinja templates for the frontend, and static assets served directly by the app.

## Overview
- Authentication with signup, email OTP verification, and login
- Habit tracking (sleep, work, water, exercise, etc.)
- Stress scanning via webcam image capture, AI feature extraction, and rule-based prediction fallback
- Dashboard with latest stress scan, habit history, health indicators, and recommendations
- Graceful offline behavior for AI or network interruptions

## Tech Stack
- Backend: FastAPI, Uvicorn, Python 3.12+
- Frontend: Jinja2 templates, Bootstrap
- Data/Services: Optional Supabase client (if configured), HTTPX for external AI chat API
- AI: Lightweight image processing with OpenCV and NumPy; optional heavier models can be lazily initialized

## Project Structure
```text
c:\projects
├─ backend/
│  └─ app/
│     ├─ ai/                 # AI feature extraction and model manager
│     ├─ db/                 # Data access (users, habits, stress_scan, supabase)
│     ├─ routes/             # FastAPI routers (ui, auth, habits, stress, dashboard, chatbot)
│     ├─ services/           # Business logic per domain
│     ├─ utils/              # Shared utilities (models, auth, time, paths, offline_storage)
│     └─ main.py             # FastAPI app, CORS, static mounts, router inclusion
├─ frontend/
│  ├─ templates/             # Jinja templates
│  └─ static/                # CSS/JS and generated scan images
└─ .env                      # Environment variables (optional)
```

Key Files:
- App entry: [main.py](file:///c:/projects/backend/app/main.py)
- UI routes: [ui.py](file:///c:/projects/backend/app/routes/ui.py)
- Auth routes/services: [auth.py (route)](file:///c:/projects/backend/app/routes/auth.py), [auth.py (service)](file:///c:/projects/backend/app/services/auth.py)
- Habits routes/services: [habits.py (route)](file:///c:/projects/backend/app/routes/habits.py), [habits.py (service)](file:///c:/projects/backend/app/services/habits.py)
- Stress routes/services: [stress.py (route)](file:///c:/projects/backend/app/routes/stress.py), [stress.py (service)](file:///c:/projects/backend/app/services/stress.py)
- Dashboard API: [dashboard.py](file:///c:/projects/backend/app/routes/dashboard.py)
- Chatbot API: [chatbot.py](file:///c:/projects/backend/app/routes/chatbot.py)
- Frontend base template: [base.html](file:///c:/projects/frontend/templates/base.html)

## Setup
1. Install Python 3.12+.
2. Create a virtual environment and install dependencies:
   ```bash
   python -m venv .venv
   .venv\Scripts\activate
   pip install fastapi uvicorn jinja2 python-dotenv httpx opencv-python numpy supabase
   ```
3. Create a `.env` file in the project root (only if you use optional integrations):
   - SUPABASE_URL, SUPABASE_KEY for database operations
   - OPENROUTER_API_KEY for chatbot responses

Example `.env`:
```
SUPABASE_URL=https://xxxx.supabase.co
SUPABASE_KEY=your-key
OPENROUTER_API_KEY=your-api-key
```

## Run
Start the dev server:
```bash
python -m uvicorn backend.app.main:app --reload --host 127.0.0.1 --port 8000
```

Open the app:
- Root: http://127.0.0.1:8000/
- Static assets served at /static and /public

## Frontend Pages
- / → Sign In (index.html)
- /signup → Sign Up
- /verify-otp → Email verification
- /homepage → Landing page with navigation
- /habit-tracker → Habit input and POST to backend
- /stress-scanner → Webcam capture, POST image to backend, shows results
- /chatbot → Simple chat UI using backend /chat
- /dashboard → Insights and recent entries

Templates live in [frontend/templates](file:///c:/projects/frontend/templates) and include:
- [base.html](file:///c:/projects/frontend/templates/base.html)
- [index.html](file:///c:/projects/frontend/templates/index.html)
- [signup.html](file:///c:/projects/frontend/templates/signup.html)
- [verify-otp.html](file:///c:/projects/frontend/templates/verify-otp.html)
- [homepage.html](file:///c:/projects/frontend/templates/homepage.html)
- [habit-tracker.html](file:///c:/projects/frontend/templates/habit-tracker.html)
- [stress-scanner.html](file:///c:/projects/frontend/templates/stress-scanner.html)
- [chatbot.html](file:///c:/projects/frontend/templates/chatbot.html)
- [dashboard.html](file:///c:/projects/frontend/templates/dashboard.html)

Static assets live in [frontend/static](file:///c:/projects/frontend/static):
- [css/styles.css](file:///c:/projects/frontend/static/css/styles.css)
- [js/main.js](file:///c:/projects/frontend/static/js/main.js)
- [js/dashboard.js](file:///c:/projects/frontend/static/js/dashboard.js)
- Generated scan images are saved into /static/scans

## API Endpoints
Auth:
- POST /signup → create user and send OTP
- POST /verify → verify email with OTP
- POST /login → login and receive bearer token

Habits:
- POST /submit-habits → save habit entry; returns success and ID

Stress:
- POST /scan → image upload (multipart) + user_id; returns features, prediction, and image_url

Dashboard:
- GET /api/latest-scan → last stress scan
- GET /api/scans?limit=N → recent scans
- GET /api/habits?limit=N → recent habits

Chatbot:
- POST /chat → message to AI; returns assistant reply or offline fallback

## How It Works
1. Users sign up and receive a 6-digit OTP by email, then verify before login.
2. Habit Tracker collects daily inputs and posts them to the backend. The service stores records and optionally computes a wellness score via the model manager.
3. Stress Scanner starts the webcam, captures frames, and posts a JPEG image to the backend. The service extracts features (emotion, posture, jaw tension) using OpenCV/NumPy and returns a stress prediction. If heavy AI models aren’t available, it uses a safe fallback.
4. The Dashboard aggregates latest scan and recent habits to present insights and recommendations.
5. Chatbot endpoint can optionally call OpenRouter for AI responses; when no API key is present, a generic offline response is provided.

## Environment & Data
- If Supabase variables are set, the backend writes records via the client; otherwise it operates locally and degrades gracefully.
- The stress service saves a representative frame to `/static/scans`, exposing it via `image_url` for display on the frontend.

## Development Notes
- Static mounts: `/static` and `/public` are created at startup and served by FastAPI
- UX depends on Bootstrap; you can customize styles in `frontend/static/css/styles.css`
- For heavier AI, consider lazy initialization to avoid slow app starts
- Windows-friendly dev: the above commands assume PowerShell on Windows

## License
This project is provided as-is for educational and wellness prototyping purposes.

