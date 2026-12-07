# MindCare – Mental Health Awareness and Helpline Directory App

A full-stack community web application built with **HTML, CSS, JavaScript, Python Flask, and SQLite** for the 3rd-Semester Information Science & Engineering (VTU) community project.

## Features
1. **Home Page** (`/`) – Project introduction, crisis banner, featured verified helplines, and module overview.
2. **Verified Helpline Directory** (`/helplines`) – Searchable and category-filterable directory with official source attribution and verification dates.
3. **Mental Health Awareness** (`/awareness`) – Non-diagnostic educational articles on stress, anxiety, depression, and emotional well-being.
4. **Self-Care Resources** (`/self-care`) – Interactive 4-4-6 guided breathing exercise, 5-4-3-2-1 grounding checklist, and browser-private (`localStorage`) journaling prompts.
5. **Break the Stigma** (`/stigma`) – Interactive Myth vs. Fact cards and supportive communication tips.
6. **Student Corner** (`/student-corner`) – Exam/campus wellness guides, student helplines, and a 25/5 Pomodoro focus timer.
7. **Contact & Feedback** (`/feedback`) – Privacy-friendly feedback form stored in SQLite.
8. **Admin Module** (`/admin/login`, `/admin`) – Protected dashboard to add, edit, and delete helplines and educational resources, and review feedback.
9. **Emergency SOS Calling System** (`/emergency-sos`, `/sos`) – Global floating red SOS button (`tel:112` direct dialler), priority-ordered Indian emergency numbers (`112`, `108`, `181`, `1098`, `14416`), and personal custom emergency contacts stored in SQLite with phone validation.
10. **SQLite Database** (`mindcare.db`) – Automatically created and seeded with verified Indian mental health helplines on first startup.

## Folder Structure
```text
mindcare/
├── app.py
├── database.py
├── requirements.txt
├── render.yaml
├── Procfile
├── mindcare.db          # Auto-created on first run
├── static/
│   ├── css/style.css
│   └── js/
│       ├── main.js
│       └── sos.js
├── templates/
│   ├── base.html
│   ├── index.html
│   ├── helplines.html
│   ├── emergency_sos.html
│   ├── awareness.html
│   ├── quiet_corner.html
│   ├── mood_space.html
│   ├── breathe.html
│   ├── stigma.html
│   ├── student_corner.html
│   ├── feedback.html
│   ├── admin_login.html
│   └── admin.html
└── tests/
    └── test_app.py
```

## How to Run (Windows PowerShell)

1. Open the `mindcare` folder in VS Code.
2. Activate the virtual environment and install dependencies (if not already installed):
   ```powershell
   .\venv\Scripts\Activate.ps1
   pip install -r requirements.txt
   ```
3. Run the Flask server:
   ```powershell
   python app.py
   ```
4. Open your browser to: `http://127.0.0.1:5000`

### Default Demo Admin Credentials
- **Username:** `admin`
- **Password:** `mindcare123`
(You can override these using `MINDCARE_ADMIN_USER`, `MINDCARE_ADMIN_PASS`, `MINDCARE_SECRET_KEY`, and optional `MINDCARE_DB_PATH` environment variables.)

## Deploy on Render

1. Push your updated `mindcare` repository to GitHub.
2. In the [Render Dashboard](https://dashboard.render.com), choose **New + -> Blueprint** (or **Web Service**) and connect your GitHub repository.
3. Render automatically detects `render.yaml` (`buildCommand: pip install -r requirements.txt`, `startCommand: gunicorn app:app`).
4. Set environment variables in Render if creating a manual Web Service:
   - `MINDCARE_SECRET_KEY`: Random secure secret string
   - `MINDCARE_ADMIN_USER`: `admin`
   - `MINDCARE_ADMIN_PASS`: Strong admin password
   - Optional: attach a Persistent Disk (e.g., `/var/data`) and set `MINDCARE_DB_PATH=/var/data/mindcare.db` so SQLite data persists across redeploys.
5. Deploy and verify `/`, `/helplines`, and `/emergency-sos` over HTTPS (mobile browsers require HTTPS or localhost for full PWA/clipboard features alongside `tel:` dialling).

## Run Automated Tests
```powershell
.\venv\Scripts\python.exe -m unittest discover -s tests -v
```
