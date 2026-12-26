
import sqlite3


def get_connection():
    return sqlite3.connect("candidates.db")


def create_database():

    with get_connection() as connection:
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

        cursor.execute("""
            CREATE TABLE IF NOT EXISTS status_history (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                candidate_id INTEGER,
                old_status TEXT,
                new_status TEXT,
                changed_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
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
                status TEXT DEFAULT 'Scheduled'
            )
        """)


def save_candidate(name, email, phone, filename,
                   score, matched_skills, missing_skills):

    status = "Shortlisted" if score >= 60 else "Pending Review"

    with get_connection() as connection:
        cursor = connection.cursor()

        cursor.execute("""
            INSERT INTO candidates (
                name, email, phone, resume_filename,
                match_score, matched_skills, missing_skills, status
            )
            VALUES (?, ?, ?, ?, ?, ?, ?, ?)
        """, (
            name, email, phone, filename, score,
            ", ".join(matched_skills),
            ", ".join(missing_skills),
            status
        ))


def get_all_candidates():

    with get_connection() as connection:
        cursor = connection.cursor()

        cursor.execute("""
            SELECT * FROM candidates ORDER BY id DESC
        """)

        return cursor.fetchall()


def update_candidate_status(candidate_id, new_status):

    with get_connection() as connection:
        cursor = connection.cursor()

        cursor.execute(
            "SELECT status FROM candidates WHERE id = ?",
            (candidate_id,)
        )

        result = cursor.fetchone()

        if result is None:
            return

        old_status = result[0]

        cursor.execute("""
            UPDATE candidates
            SET status = ?
            WHERE id = ?
        """, (new_status, candidate_id))

        if old_status != new_status:
            cursor.execute("""
                INSERT INTO status_history
                (candidate_id, old_status, new_status)
                VALUES (?, ?, ?)
            """, (candidate_id, old_status, new_status))


def get_candidate_status_history(candidate_id):

    with get_connection() as connection:
        cursor = connection.cursor()

        cursor.execute("""
            SELECT old_status, new_status, changed_at
            FROM status_history
            WHERE candidate_id = ?
            ORDER BY id DESC
        """, (candidate_id,))

        return cursor.fetchall()


def schedule_interview(candidate_id, interview_date, interview_time,
                       interview_mode, meeting_link):

    with get_connection() as connection:
        cursor = connection.cursor()

        cursor.execute("""
            INSERT INTO interviews (
                candidate_id, interview_date, interview_time,
                interview_mode, meeting_link
            )
            VALUES (?, ?, ?, ?, ?)
        """, (
            candidate_id, interview_date, interview_time,
            interview_mode, meeting_link
        ))


def get_all_interviews():

    with get_connection() as connection:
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

        return cursor.fetchall()
