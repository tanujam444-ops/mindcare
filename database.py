"""SQLite database initialization, helpers, and verified seed data for MindCare."""

from pathlib import Path
import sqlite3
from werkzeug.security import generate_password_hash

BASE_DIR = Path(__file__).resolve().parent
DATABASE_PATH = BASE_DIR / "mindcare.db"

HELPLINE_CATEGORIES = [
    "Government & National",
    "24/7 Crisis & Suicide Prevention",
    "Student & Youth",
    "Psychosocial Counseling",
    "Emergency Services",
]

RESOURCE_MODULES = [
    "Awareness",
    "Self-Care",
    "Break the Stigma",
    "Student Corner",
]

PRIORITY_EMERGENCY_CONTACTS = [
    {
        "priority": 1,
        "priority_label": "Priority 1 • Critical",
        "urgency": "critical",
        "number": "112",
        "name": "National Emergency",
        "service_tag": "ERSS India",
        "hours": "24/7 • Toll-Free",
        "description": "Unified single national emergency number for immediate police, fire, ambulance, and crisis dispatch anywhere in India.",
    },
    {
        "priority": 2,
        "priority_label": "Priority 2 • Medical",
        "urgency": "high",
        "number": "108",
        "name": "Ambulance",
        "service_tag": "Medical Response",
        "hours": "24/7 • Toll-Free",
        "description": "Rapid 24/7 emergency medical response and ambulance dispatch for accidents, acute illness, and urgent hospital transport.",
    },
    {
        "priority": 3,
        "priority_label": "Priority 3 • Safety",
        "urgency": "high",
        "number": "181",
        "name": "Women Helpline",
        "service_tag": "Women Safety",
        "hours": "24/7 • Toll-Free",
        "description": "Dedicated 24-hour helpline offering immediate crisis intervention, safety assistance, and support for women in distress.",
    },
    {
        "priority": 4,
        "priority_label": "Priority 4 • Youth Protection",
        "urgency": "medium",
        "number": "1098",
        "name": "Child Helpline",
        "service_tag": "Childline India",
        "hours": "24/7 • Toll-Free",
        "description": "National 24/7 emergency outreach line for children and adolescents under 18 needing urgent care, rescue, or protection.",
    },
    {
        "priority": 5,
        "priority_label": "Priority 5 • Mental Health",
        "urgency": "support",
        "number": "14416",
        "name": "Tele-MANAS Mental Health Support",
        "service_tag": "MoHFW & NIMHANS",
        "hours": "24/7 • Toll-Free",
        "description": "Free, confidential round-the-clock tele-mental health counseling in 20+ Indian languages by the Ministry of Health & Family Welfare.",
    },
]

CUSTOM_CONTACT_PRIORITIES = {
    1: "Priority 1 — Critical (Call First)",
    2: "Priority 2 — High",
    3: "Priority 3 — Medium",
    4: "Priority 4 — Standard",
}


def get_db_connection(db_path: Path | None = None) -> sqlite3.Connection:
    """Return a SQLite connection configured with Row factory and foreign keys."""
    target = db_path or DATABASE_PATH
    conn = sqlite3.connect(str(target))
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA foreign_keys = ON;")
    return conn


def init_db(
    db_path: Path | None = None,
    admin_username: str = "admin",
    admin_password: str = "mindcare123",
) -> None:
    """Create database tables if missing and insert verified initial seed data."""
    conn = get_db_connection(db_path)
    try:
        conn.executescript(
            """
            CREATE TABLE IF NOT EXISTS helplines (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                name TEXT NOT NULL,
                category TEXT NOT NULL,
                phone TEXT NOT NULL,
                hours TEXT NOT NULL,
                languages TEXT NOT NULL,
                description TEXT NOT NULL,
                source_name TEXT NOT NULL,
                source_url TEXT NOT NULL,
                verified_date TEXT NOT NULL,
                is_emergency INTEGER NOT NULL DEFAULT 0,
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
            );

            CREATE TABLE IF NOT EXISTS resources (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                title TEXT NOT NULL,
                module TEXT NOT NULL,
                category TEXT NOT NULL,
                summary TEXT NOT NULL,
                content TEXT NOT NULL,
                tips TEXT NOT NULL,
                source_note TEXT NOT NULL,
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
            );

            CREATE TABLE IF NOT EXISTS feedback (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                name TEXT NOT NULL,
                email TEXT,
                category TEXT NOT NULL,
                rating INTEGER NOT NULL CHECK(rating BETWEEN 1 AND 5),
                message TEXT NOT NULL,
                status TEXT NOT NULL DEFAULT 'New',
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
            );

            CREATE TABLE IF NOT EXISTS admins (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                username TEXT UNIQUE NOT NULL,
                password_hash TEXT NOT NULL
            );

            CREATE TABLE IF NOT EXISTS custom_emergency_contacts (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                owner_key TEXT NOT NULL,
                name TEXT NOT NULL,
                relationship TEXT NOT NULL,
                phone TEXT NOT NULL,
                dial_number TEXT NOT NULL,
                priority INTEGER NOT NULL DEFAULT 1 CHECK(priority BETWEEN 1 AND 5),
                notes TEXT NOT NULL DEFAULT '',
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
            );

            CREATE INDEX IF NOT EXISTS idx_custom_sos_owner_priority
                ON custom_emergency_contacts (owner_key, priority, id);
            """
        )

        # Seed verified helplines only when the table is empty
        existing_helplines = conn.execute("SELECT COUNT(*) FROM helplines").fetchone()[0]
        if existing_helplines == 0:
            verified_helplines = [
                (
                    "Tele-MANAS (National Tele Mental Health Programme)",
                    "Government & National",
                    "14416 / 1800-891-4416",
                    "24/7",
                    "English, Hindi, Kannada & 20+ regional languages",
                    "Free, confidential, round-the-clock tele-mental health support launched by the Ministry of Health and Family Welfare, Government of India, with NIMHANS as the apex coordinating center.",
                    "Ministry of Health and Family Welfare, Govt. of India",
                    "https://telemanas.mohfw.gov.in",
                    "2026-12-05",
                    1,
                ),
                (
                    "KIRAN Mental Health Rehabilitation Helpline",
                    "Government & National",
                    "1800-599-0019",
                    "24/7",
                    "13 languages (including English, Hindi, Kannada, Tamil, Telugu, Marathi)",
                    "Toll-free national helpline by DEPwD, Ministry of Social Justice and Empowerment for early screening, psychological first aid, distress support, and referrals to mental health professionals.",
                    "DEPwD, Ministry of Social Justice and Empowerment (PIB)",
                    "https://depwd.gov.in",
                    "2026-12-05",
                    0,
                ),
                (
                    "NIMHANS Psychosocial Support Helpline",
                    "Psychosocial Counseling",
                    "080-46110007",
                    "24/7",
                    "English, Hindi, Kannada",
                    "Dedicated 24/7 psychosocial support and mental health guidance line associated with the National Institute of Mental Health and Neuro Sciences (NIMHANS), Bengaluru, Karnataka.",
                    "NIMHANS, Bengaluru (Official Directory)",
                    "https://nimhans.ac.in",
                    "2026-12-05",
                    0,
                ),
                (
                    "Manodarpan Student Support Helpline",
                    "Student & Youth",
                    "8448440632",
                    "Toll-free counseling service (check official portal for slot hours)",
                    "English, Hindi & regional support",
                    "Initiative by the Ministry of Education, Government of India, offering psychosocial support to students, teachers, and families for academic stress and emotional well-being.",
                    "Ministry of Education, Govt. of India (Manodarpan)",
                    "https://manodarpan.education.gov.in",
                    "2026-12-05",
                    0,
                ),
                (
                    "iCALL Psychosocial Helpline (TISS)",
                    "Psychosocial Counseling",
                    "022-25521111 / +91 9152987821",
                    "Monday to Saturday, 8:00 AM – 10:00 PM (Closed Sunday)",
                    "English, Hindi, Marathi, Gujarati, Bengali, Assamese, Malayalam",
                    "Confidential telephone and email (icall@tiss.edu) counseling service run by trained professionals at the Tata Institute of Social Sciences (TISS), Mumbai.",
                    "Tata Institute of Social Sciences (TISS / iCALL)",
                    "https://icallhelpline.org",
                    "2026-12-05",
                    0,
                ),
                (
                    "Vandrevala Foundation Helpline",
                    "24/7 Crisis & Suicide Prevention",
                    "+91 9999 666 555",
                    "24/7",
                    "English, Hindi & multiple Indian languages",
                    "Free, confidential 24/7 mental health and crisis counseling via phone call and WhatsApp, plus email support at help@vandrevalafoundation.com.",
                    "Vandrevala Foundation / DEPwD Directory",
                    "https://www.vandrevalafoundation.com",
                    "2026-12-05",
                    1,
                ),
                (
                    "AASRA Suicide Prevention Helpline",
                    "24/7 Crisis & Suicide Prevention",
                    "+91 22 2754 6669",
                    "24/7",
                    "English, Hindi",
                    "Confidential, non-judgmental crisis intervention and emotional support helpline operated by trained volunteers in Navi Mumbai for individuals experiencing severe distress.",
                    "AASRA Official Website",
                    "https://www.aasra.info",
                    "2026-12-05",
                    1,
                ),
                (
                    "Childline India (For Minors Under 18)",
                    "Student & Youth",
                    "1098",
                    "24/7",
                    "All India (Multilingual)",
                    "National 24/7 emergency outreach service for children and adolescents under 18 in distress or needing care and protection; integrated with ERSS 112.",
                    "Ministry of Women and Child Development (PIB, Govt. of India)",
                    "https://wcd.gov.in",
                    "2026-12-05",
                    0,
                ),
                (
                    "Emergency Response Support System (ERSS)",
                    "Emergency Services",
                    "112",
                    "24/7",
                    "All India (Multilingual)",
                    "Unified single national emergency number for immediate police, ambulance, medical, and crisis dispatch anywhere in India.",
                    "Ministry of Home Affairs, Govt. of India",
                    "https://112.gov.in",
                    "2026-12-05",
                    1,
                ),
            ]
            conn.executemany(
                """
                INSERT INTO helplines (
                    name, category, phone, hours, languages, description,
                    source_name, source_url, verified_date, is_emergency
                ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                """,
                verified_helplines,
            )

        # Seed educational resources only when empty
        existing_resources = conn.execute("SELECT COUNT(*) FROM resources").fetchone()[0]
        if existing_resources == 0:
            seed_resources = [
                (
                    "Understanding Stress & Burnout",
                    "Awareness",
                    "Stress",
                    "Learn how acute academic or life stress differs from chronic burnout, and recognize early physical and emotional signals.",
                    "Stress is the body's natural response to pressure or demand. Short bursts of stress before an exam or presentation can heighten focus, but prolonged stress without recovery leads to exhaustion, irritability, sleep disruption, and difficulty concentrating.",
                    "Break big tasks into 25-minute blocks|Maintain consistent sleep and hydration|Talk early with a trusted mentor or counselor if stress lingers for weeks",
                    "Educational overview aligned with WHO & NIMHANS wellness guidance (non-diagnostic).",
                ),
                (
                    "Recognizing Anxiety Gently",
                    "Awareness",
                    "Anxiety",
                    "Understand the difference between everyday nervousness and persistent anxiety that interferes with daily routines.",
                    "Everyday worry usually fades once a trigger passes, such as finishing a viva or submitting an assignment. Persistent anxiety may bring racing thoughts, restlessness, muscle tension, rapid heartbeat, or avoidance of routine tasks even when no immediate threat exists.",
                    "Practice slow exhale-focused breathing|Limit excessive caffeine during high-pressure weeks|Consult a qualified psychologist or physician if anxiety disrupts daily life",
                    "General mental health literacy resource; not a clinical assessment.",
                ),
                (
                    "Understanding Depression & Persistent Low Mood",
                    "Awareness",
                    "Depression",
                    "Differentiate temporary sadness from ongoing low mood and learn supportive first steps for reaching out.",
                    "Everyone experiences sad or low days after setbacks. Depression involves persistent low mood, loss of interest in activities once enjoyed, changes in appetite or sleep, low energy, or feelings of hopelessness lasting two weeks or more. It is a treatable health condition, not a personal failure.",
                    "Avoid isolating yourself—stay connected with one trusted person|Keep gentle daily routines (sunlight, meals, short walks)|Reach out to Tele-MANAS (14416) or a qualified mental health specialist",
                    "Educational awareness summary; seek licensed clinical support for evaluation.",
                ),
                (
                    "Building Everyday Emotional Well-Being",
                    "Awareness",
                    "Emotional Well-Being",
                    "Practical habits that strengthen emotional resilience, healthy boundaries, and supportive campus relationships.",
                    "Emotional well-being is not about feeling happy all the time; it is the ability to notice your feelings, cope with setbacks constructively, ask for help without shame, and maintain balance between responsibilities and rest.",
                    "Check in with yourself daily without self-judgment|Set healthy screen and study boundaries before sleep|Keep emergency and counseling numbers saved before you ever need them",
                    "Preventive well-being education; complements professional care when needed.",
                ),
                (
                    "Healthy Exam & Viva Preparation",
                    "Student Corner",
                    "Exam Stress",
                    "Structured study habits and calm pre-exam routines tailored for VTU semester exams and internals.",
                    "Last-minute cramming spikes cortisol and reduces memory retention. Spacing revision over days, practicing past question papers in calm blocks, and protecting 7 hours of sleep before an exam improve both recall and emotional steadiness.",
                    "Use the Pomodoro 25/5 focus timer|Review one unit summary at a time instead of comparing notes with anxious peers|Reach out to Manodarpan (8448440632) or your campus counselor if exam panic feels overwhelming",
                    "Student wellness guidance (non-clinical).",
                ),
                (
                    "Managing Comparison, Hostels & Placement Pressure",
                    "Student Corner",
                    "Campus Life",
                    "Navigate homesickness, peer comparison, and career uncertainty during engineering semesters.",
                    "College transitions often bring silent pressure—living away from family, comparing CGPA or coding skills online, and worrying about placements. Everyone's learning timeline is different, and asking for academic or emotional support shows self-awareness.",
                    "Mute social feeds that trigger unfair comparison during exam weeks|Schedule regular calls with family or trusted friends|Talk to faculty mentors or a qualified counselor early",
                    "Student well-being resource for engineering undergraduates.",
                ),
                (
                    "4-4-6 Calming Breath & Grounding",
                    "Self-Care",
                    "Relaxation",
                    "Simple breathing and sensory grounding habits to help settle a busy mind during tense moments.",
                    "Slowing your exhale signals your nervous system to step out of fight-or-flight mode. Pairing gentle breathing with the 5-4-3-2-1 sensory check anchors your attention in the present room. Self-care tools support everyday calm and are not medical treatment.",
                    "Inhale for 4 seconds, hold gently for 4, exhale slowly for 6|Name 5 things you see and 4 things you can touch|Seek professional care if panic or distress persists",
                    "Wellness relaxation practice; not a substitute for clinical therapy.",
                ),
            ]
            conn.executemany(
                """
                INSERT INTO resources (
                    title, module, category, summary, content, tips, source_note
                ) VALUES (?, ?, ?, ?, ?, ?, ?)
                """,
                seed_resources,
            )

        # Ensure default admin account exists
        existing_admin = conn.execute(
            "SELECT id FROM admins WHERE username = ?", (admin_username,)
        ).fetchone()
        if existing_admin is None:
            conn.execute(
                "INSERT INTO admins (username, password_hash) VALUES (?, ?)",
                (admin_username, generate_password_hash(admin_password)),
            )

        conn.commit()
    finally:
        conn.close()
