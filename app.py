
import streamlit as st
import pandas as pd
import smtplib
import os
import base64
from pathlib import Path
from email.mime.text import MIMEText

from google.auth.transport.requests import Request
from google.oauth2.credentials import Credentials
from google_auth_oauthlib.flow import InstalledAppFlow
from googleapiclient.discovery import build
from email.message import EmailMessage
from io import BytesIO
from reportlab.lib.pagesizes import A4
from reportlab.pdfgen import canvas
from reportlab.lib.utils import simpleSplit
from resume_parser import extract_resume_text
from skill_extractor import extract_skills
from job_matcher import calculate_match_score
from candidate_info import extract_candidate_info
from database import (
    create_database,
    save_candidate,
    get_all_candidates,
    update_candidate_status,
    get_candidate_status_history,
    schedule_interview,
    get_all_interviews
)

def create_excel_report(records):

    columns = [
        "Candidate ID",
        "Candidate Name",
        "Email",
        "Phone",
        "Resume Filename",
        "Match Score",
        "Matched Skills",
        "Missing Skills",
        "Status"
    ]

    df = pd.DataFrame(records, columns=[
        "ID", "Name", "Email", "Phone",
        "Resume Filename", "Match Score",
        "Matched Skills", "Missing Skills", "Status"
    ])

    output = BytesIO()

    with pd.ExcelWriter(output, engine="openpyxl") as writer:
        df.to_excel(writer, index=False, sheet_name="Candidates")

    output.seek(0)

    return output
def create_pdf_report(records):

    output = BytesIO()

    pdf = canvas.Canvas(output, pagesize=A4)

    width, height = A4
    y = height - 50

    pdf.setFont("Helvetica-Bold", 16)
    pdf.drawString(50, y, "AI Resume Screening Report")

    y -= 40

    for record in records:

        if y < 130:
            pdf.showPage()
            y = height - 50

        pdf.setFont("Helvetica-Bold", 12)
        pdf.drawString(50, y, f"Candidate: {record[1]}")
        y -= 20

        pdf.setFont("Helvetica", 10)

        details = [
            f"Email: {record[2]}",
            f"Phone: {record[3]}",
            f"Resume: {record[4]}",
            f"Match Score: {record[5]}%",
            f"Matched Skills: {record[6]}",
            f"Missing Skills: {record[7]}",
            f"Status: {record[8]}"
        ]

        for detail in details:
            lines = simpleSplit(detail, "Helvetica", 10, width - 100)

            for line in lines:
                if y < 50:
                    pdf.showPage()
                    y = height - 50

                pdf.drawString(50, y, line)
                y -= 15

        y -= 20

    pdf.save()

    output.seek(0)

    return output
def send_shortlist_email(candidate_email, candidate_name):

    service = get_gmail_service()

    message = MIMEText(f"""
Dear {candidate_name},

Congratulations!

We are pleased to inform you that you have been shortlisted
for the next stage of our recruitment process.

Our recruitment team will contact you with further details.

Best regards,
Recruitment Team
""")

    message["to"] = candidate_email
    message["subject"] = "Congratulations! You Have Been Shortlisted"

    raw_message = base64.urlsafe_b64encode(
        message.as_bytes()
    ).decode()

    service.users().messages().send(
        userId="me",
        body={"raw": raw_message}
    ).execute()

    return True
def send_interview_email(candidate_email, candidate_name,
                         interview_date, interview_time,
                         interview_mode, meeting_link):

    service = get_gmail_service()

    message = MIMEText(f"""
Dear {candidate_name},

Your interview has been scheduled successfully.

Interview Details:

Date: {interview_date}
Time: {interview_time}
Mode: {interview_mode}
Meeting Link / Location: {meeting_link}

Please be available at the scheduled time.

Best regards,
Recruitment Team
""")

    message["to"] = candidate_email
    message["subject"] = "Your Interview Has Been Scheduled"

    raw_message = base64.urlsafe_b64encode(
        message.as_bytes()
    ).decode()

    service.users().messages().send(
        userId="me",
        body={"raw": raw_message}
    ).execute()

    return True
SCOPES = ["https://www.googleapis.com/auth/gmail.send"]


def get_gmail_service():

    creds = None

    if os.path.exists("token.json"):
        creds = Credentials.from_authorized_user_file(
            "token.json", SCOPES
        )

    if not creds or not creds.valid:

        if creds and creds.expired and creds.refresh_token:
            creds.refresh(Request())

        else:
            project_folder = Path(__file__).resolve().parent

            credentials_path = project_folder / "credentials.json"
            token_path = project_folder / "token.json"

            flow = InstalledAppFlow.from_client_secrets_file(
                str(credentials_path), SCOPES
            )

            creds = flow.run_local_server(port=0)

        with open("token.json", "w") as token:
            token.write(creds.to_json())

    service = build("gmail", "v1", credentials=creds)

    return service
st.set_page_config(
    page_title="AI Resume Screening System",
    page_icon="📄",
    layout="wide"
)
# Create SQLite database
create_database()
st.title("AI-Based Resume Screening and Recruitment Agent")

st.write("Welcome to the AI Resume Screening System!")

st.subheader("Recruiter Dashboard")

st.info(
    "Upload candidate resumes and enter a job description "
    "to compare and rank candidates."
)

# Job Description
st.subheader("Job Description")

job_description = st.text_area(
    "Enter the job description here:",
    height=180,
    placeholder="Enter job requirements, skills, qualifications..."
)

# Display required skills
if job_description.strip():
    job_skills = extract_skills(job_description)

    st.write("### Required Skills")

    if job_skills:
        st.write(", ".join(job_skills))
    else:
        st.warning("No matching skills found.")

# Resume Upload
st.subheader("Upload Candidate Resumes")

uploaded_files = st.file_uploader(
    "Choose PDF or DOCX resume files",
    type=["pdf", "docx"],
    accept_multiple_files=True
)

# Store extracted candidate information
candidate_results = []

if uploaded_files:
    st.success(
        f"{len(uploaded_files)} resume(s) uploaded successfully!"
    )

    for file in uploaded_files:
        st.write("### 📄", file.name)

        try:
            resume_text = extract_resume_text(file)

            if resume_text.strip():
                st.text_area(
                    "Extracted Resume Text",
                    resume_text,
                    height=150,
                    key=file.name
                )

                resume_skills = extract_skills(resume_text)
                candidate_info = extract_candidate_info(resume_text)

                st.write("### Candidate Information")

                st.write("Name:", candidate_info["name"])
                st.write("Email:", candidate_info["email"])
                st.write("Phone:", candidate_info["phone"])
                st.write("**Extracted Skills:**")
                st.write(", ".join(resume_skills))

                candidate_results.append({
                    "name": file.name,
                    "text": resume_text,
                    "skills": resume_skills
                })

            else:
                st.warning("No readable text found.")

        except Exception as e:
            st.error(f"Could not read {file.name}: {e}")

# Resume Matching
st.write("---")

if st.button("Start Resume Screening"):

    if not job_description.strip():
        st.warning("Please enter a job description.")

    elif not candidate_results:
        st.warning("Please upload readable resume files.")

    else:
        st.subheader("Candidate Matching Results")

        results = []

        for candidate in candidate_results:

            score = calculate_match_score(
                candidate["text"],
                job_description
            )
            # Extract candidate information
            info = extract_candidate_info(candidate["text"])

            # Save candidate details in database
            save_candidate(
                info["name"],
                info["email"],
                info["phone"],
                candidate["name"],
                score["match_score"],
                score["matched_skills"],
                score["missing_skills"]
            )
            results.append({
                "name": candidate["name"],
                **score
            })

        # Rank candidates by match score
        results.sort(
            key=lambda x: x["match_score"],
            reverse=True
        )

        for rank, result in enumerate(results, start=1):

            st.write(f"### Rank {rank}: {result['name']}")

            st.metric(
                "Resume Match Score",
                f"{result['match_score']}%"
            )

            st.write(
                f"Text Similarity: {result['text_similarity']}%"
            )

            st.write(
                f"Skill Match: {result['skill_match']}%"
            )

            st.write("**Matched Skills:**")
            st.write(
                ", ".join(result["matched_skills"]) or "None"
            )

            st.write("**Missing Skills:**")
            st.write(
                ", ".join(result["missing_skills"]) or "None"
            )

            st.divider()

        st.caption(
            "Scores are automated indicators for recruiter review, "
            "not hiring decisions."
        )
# Saved Candidate Records
st.write("---")
st.subheader("Saved Candidate Records")
records = get_all_candidates()
if records:
    excel_file = create_excel_report(records)

    st.download_button(
        label="Download Candidate Report (Excel)",
        data=excel_file,
        file_name="Candidate_Report.xlsx",
        mime="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet"
    )
    pdf_file = create_pdf_report(records)

    st.download_button(
        label="Download Candidate Report (PDF)",
        data=pdf_file,
        file_name="Candidate_Report.pdf",
        mime="application/pdf"
    )
else:
    st.info("No candidate records available to download.")
records = get_all_candidates()
# Candidate Statistics
total_candidates = len(records)

shortlisted_count = sum(
    1 for record in records
    if record[8] == "Shortlisted"
)

pending_count = sum(
    1 for record in records
    if record[8] == "Pending Review"
)

st.write("---")
st.subheader("Recruitment Statistics")

col1, col2, col3 = st.columns(3)

with col1:
    st.metric("Total Candidates", total_candidates)

with col2:
    st.metric("Shortlisted Candidates", shortlisted_count)

with col3:
    st.metric("Pending Review", pending_count)
    # Candidate Search
st.subheader("Search Candidates")

search_query = st.text_input(
    "Search by Name, Email, or Resume Filename",
    placeholder="Enter candidate name, email, or filename"
)
#Candidate Status Filter
status_filter = st.selectbox(
    "Filter Candidates by Status",
    ["All", "Shortlisted", "Pending Review"]
)
# Filter candidates by status
if status_filter == "All":
    filtered_records = records
else:
    filtered_records = [
        record for record in records
        if record[8] == status_filter
    ]

# Search candidates by name, email, or resume filename
if search_query:
    filtered_records = [
        record for record in filtered_records
        if search_query.lower() in str(record[1]).lower()
        or search_query.lower() in str(record[2]).lower()
        or search_query.lower() in str(record[4]).lower()
    ]
    # Candidate Profile Selection
st.write("---")
st.subheader("View Candidate Profile")

if filtered_records:

    candidate_options = {
        f"{record[1]} - {record[4]} (ID: {record[0]})": record
        for record in filtered_records
    }

    selected_candidate_name = st.selectbox(
        "Select a Candidate",
        list(candidate_options.keys())
    )

    selected_candidate = candidate_options[selected_candidate_name]
        # Display Candidate Details
    st.write("### Candidate Information")

    st.write("**Candidate Name:**", selected_candidate[1])
    st.write("**Email:**", selected_candidate[2])
    st.write("**Phone:**", selected_candidate[3])
    st.write("**Resume Filename:**", selected_candidate[4])

    st.write("### Screening Results")

    st.metric("Match Score", f"{selected_candidate[5]}%")

    st.write("**Matched Skills:**", selected_candidate[6])
    st.write("**Missing Skills:**", selected_candidate[7])
    st.write("**Status:**", selected_candidate[8])
    st.write("### Candidate Status History")

    history = get_candidate_status_history(
        selected_candidate[0]
    )

    if history:
        history_df = pd.DataFrame(
            history,
            columns=[
                "Previous Status",
                "New Status",
                "Changed At"
            ]
        )

        st.dataframe(history_df, width="stretch")

    else:
        st.info("No status changes recorded yet.")
    st.write("### Update Candidate Status")

    new_status = st.selectbox(
        "Choose New Status",
        ["Pending Review", "Shortlisted", "Rejected"],
        index=["Pending Review", "Shortlisted", "Rejected"].index(
            selected_candidate[8]
            if selected_candidate[8] in ["Pending Review", "Shortlisted", "Rejected"]
            else "Pending Review"
        )
    )

    if st.button("Update Status"):
        update_candidate_status(
            selected_candidate[0],
            new_status
        )

        st.success("Candidate status updated successfully!")
        st.rerun()
if filtered_records:

    import pandas as pd

    df = pd.DataFrame(
        filtered_records,
        columns=[
            "ID",
            "Name",
            "Email",
            "Phone",
            "Resume Filename",
            "Match Score",
            "Matched Skills",
            "Missing Skills",
            "Status"
        ]
    )

    st.dataframe(df, width="stretch")

else:
    st.info("No candidate records found in the database.")
    # Shortlisted Candidates Dashboard
st.write("---")
st.subheader("Shortlisted Candidates")

all_records = get_all_candidates()

shortlisted_records = [
    record for record in all_records
    if record[8] == "Shortlisted"
]

if shortlisted_records:

    import pandas as pd

    shortlisted_df = pd.DataFrame(
        shortlisted_records,
        columns=[
            "ID",
            "Name",
            "Email",
            "Phone",
            "Resume Filename",
            "Match Score",
            "Matched Skills",
            "Missing Skills",
            "Status"
        ]
    )

    st.dataframe(shortlisted_df, width="stretch")

else:
    st.info("No shortlisted candidates found yet.")
# Email Notifications
st.write("---")
st.subheader("Email Notifications")
if st.button("Connect Gmail"):

    try:
        service = get_gmail_service()

        st.success("Gmail connected successfully!")

    except Exception as e:
        st.error(f"Gmail connection failed: {e}")

records = get_all_candidates()

shortlisted_candidates = [
    record for record in records
    if record[8] == "Shortlisted"
]

if shortlisted_candidates:

    candidate_options = {
        f"{record[1]} ({record[2]})": record
        for record in shortlisted_candidates
    }

    selected_email_candidate = st.selectbox(
        "Select Shortlisted Candidate",
        list(candidate_options.keys())
    )

    selected_record = candidate_options[selected_email_candidate]

    if st.button("Send Shortlist Email"):

        try:
            send_shortlist_email(
                selected_record[2],
                selected_record[1]
            )

            st.success(
                f"Shortlist email sent successfully to {selected_record[1]}!"
            )

        except Exception as e:
            st.error(f"Email sending failed: {e}")

else:
    st.info("No shortlisted candidates available for email notification.")
# Interview Scheduling
st.write("---")
st.header("Interview Scheduling")

records = get_all_candidates()

shortlisted_candidates = [
    record for record in records
    if record[8] == "Shortlisted"
]

if shortlisted_candidates:

    candidate_options = {
        f"{record[1]} ({record[2]})": record[0]
        for record in shortlisted_candidates
    }

    selected_candidate = st.selectbox(
        "Select Candidate for Interview",
        list(candidate_options.keys())
    )

    candidate_id = candidate_options[selected_candidate]

    interview_date = st.date_input(
        "Select Interview Date"
    )

    interview_time = st.time_input(
        "Select Interview Time"
    )

    interview_mode = st.selectbox(
        "Interview Mode",
        ["Online", "Offline"]
    )

    meeting_link = st.text_input(
        "Meeting Link / Interview Location"
    )

    if st.button("Schedule Interview"):

        try:
            schedule_interview(
                candidate_id,
                str(interview_date),
                str(interview_time),
                interview_mode,
                meeting_link
            )

            candidate_record = next(
                record for record in shortlisted_candidates
                if record[0] == candidate_id
            )

            send_interview_email(
                candidate_record[2],
                candidate_record[1],
                str(interview_date),
                str(interview_time),
                interview_mode,
                meeting_link
            )

            st.success("Interview scheduled successfully!")
            st.success("Interview notification email sent to candidate!")

        except Exception as e:
            st.error(f"Error: {e}")

else:
    st.info("No shortlisted candidates available.")
# Scheduled Interview Records

st.write("---")
st.header("Scheduled Interview Records")

interviews = get_all_interviews()

if interviews:

    interview_df = pd.DataFrame(interviews, columns=[
        "Interview ID",
        "Candidate Name",
        "Email",
        "Interview Date",
        "Interview Time",
        "Mode",
        "Meeting Link / Location",
        "Status"
    ])

    st.dataframe(interview_df, use_container_width=True)

else:
    st.info("No interviews scheduled yet.")