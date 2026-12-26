
import sqlite3

def create_database():

    connection = sqlite3.connect("candidates.db")
    cursor = connection.cursor()

    cursor.execute("""
        CREATE TABLE IF NOT EXISTS candidates (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            name TEXT,
            email TEXT,
            phone TEXT,
            resume_filename TEXT,
            match_score REAL,
            matched_skills TEXT,
            missing_skills TEXT,
            status TEXT DEFAULT 'Pending Review'
        )
    """)

    # Check whether status column already exists
    cursor.execute("PRAGMA table_info(candidates)")
    columns = [column[1] for column in cursor.fetchall()]

    if "status" not in columns:
        cursor.execute(
            "ALTER TABLE candidates ADD COLUMN status TEXT DEFAULT 'Pending Review'"
        )
    # Create Candidate Status History Table
    cursor.execute("""
        CREATE TABLE IF NOT EXISTS status_history (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            candidate_id INTEGER,
            old_status TEXT,
            new_status TEXT,
            changed_at DATETIME DEFAULT CURRENT_TIMESTAMP,
            FOREIGN KEY (candidate_id) REFERENCES candidates(id)
        )
    """)
    cursor.execute("""
        CREATE TABLE IF NOT EXISTS interviews (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            candidate_id INTEGER,
            interview_date TEXT,
            interview_time TEXT,
            interview_mode TEXT,
            meeting_link TEXT,
            status TEXT DEFAULT 'Scheduled',
            FOREIGN KEY (candidate_id) REFERENCES candidates(id)
        )
    """)
    connection.commit()
    connection.close()


def save_candidate(name, email, phone, filename,
                   score, matched_skills, missing_skills):

    connection = sqlite3.connect("candidates.db")
    cursor = connection.cursor()

    # Set candidate status using 60% threshold
    if score >= 60:
        status = "Shortlisted"
    else:
        status = "Pending Review"

    cursor.execute("""
        INSERT INTO candidates (
            name, email, phone, resume_filename,
            match_score, matched_skills, missing_skills, status
        )
        VALUES (?, ?, ?, ?, ?, ?, ?, ?)
    """, (
        name,
        email,
        phone,
        filename,
        score,
        ", ".join(matched_skills),
        ", ".join(missing_skills),
        status
    ))

    connection.commit()
    connection.close()


def get_all_candidates():

    connection = sqlite3.connect("candidates.db")
    cursor = connection.cursor()

    cursor.execute("SELECT * FROM candidates")

    records = cursor.fetchall()

    connection.close()

    return records
def update_candidate_status(candidate_id, new_status):

    connection = sqlite3.connect("candidates.db")
    cursor = connection.cursor()

    # Get the candidate's previous status
    cursor.execute(
        "SELECT status FROM candidates WHERE id = ?",
        (candidate_id,)
    )

    result = cursor.fetchone()

    if result is None:
        connection.close()
        return

    old_status = result[0]

    # Update candidate status
    cursor.execute("""
        UPDATE candidates
        SET status = ?
        WHERE id = ?
    """, (new_status, candidate_id))

    # Save status change in history
    if old_status != new_status:
        cursor.execute("""
            INSERT INTO status_history (
                candidate_id,
                old_status,
                new_status
            )
            VALUES (?, ?, ?)
        """, (
            candidate_id,
            old_status,
            new_status
        ))

    connection.commit()
    connection.close()
def get_candidate_status_history(candidate_id):

    connection = sqlite3.connect("candidates.db")
    cursor = connection.cursor()

    cursor.execute("""
        SELECT old_status, new_status, changed_at
        FROM status_history
        WHERE candidate_id = ?
        ORDER BY id DESC
    """, (candidate_id,))

    history = cursor.fetchall()

    connection.close()

    return history
def schedule_interview(candidate_id, interview_date, interview_time,
                       interview_mode, meeting_link):

    connection = sqlite3.connect("candidates.db")
    cursor = connection.cursor()

    cursor.execute("""
        INSERT INTO interviews (
            candidate_id,
            interview_date,
            interview_time,
            interview_mode,
            meeting_link
        )
        VALUES (?, ?, ?, ?, ?)
    """, (
        candidate_id,
        interview_date,
        interview_time,
        interview_mode,
        meeting_link
    ))

    connection.commit()
    connection.close()
def get_all_interviews():

    connection = sqlite3.connect("candidates.db")
    cursor = connection.cursor()

    cursor.execute("""
        SELECT
            interviews.id,
            candidates.name,
            candidates.email,
            interviews.interview_date,
            interviews.interview_time,
            interviews.interview_mode,
            interviews.meeting_link,
            interviews.status
        FROM interviews
        JOIN candidates
        ON interviews.candidate_id = candidates.id
        ORDER BY interviews.interview_date ASC
    """)

    interviews = cursor.fetchall()

    connection.close()

    return interviews