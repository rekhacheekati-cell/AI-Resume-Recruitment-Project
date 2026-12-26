
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.metrics.pairwise import cosine_similarity
from skill_extractor import extract_skills


def calculate_match_score(resume_text, job_description):

    # Compare resume and job description using TF-IDF
    try:
        vectorizer = TfidfVectorizer(stop_words="english")

        vectors = vectorizer.fit_transform([
            job_description,
            resume_text
        ])

        text_similarity = cosine_similarity(
            vectors[0:1],
            vectors[1:2]
        )[0][0] * 100

    except ValueError:
        text_similarity = 0

    # Extract skills
    job_skills = extract_skills(job_description)
    resume_skills = extract_skills(resume_text)

    # Find matched and missing skills
    matched_skills = [
        skill for skill in job_skills
        if skill in resume_skills
    ]

    missing_skills = [
        skill for skill in job_skills
        if skill not in resume_skills
    ]

    # Calculate skill matching percentage
    if job_skills:
        skill_match = (
            len(matched_skills) / len(job_skills)
        ) * 100

        # Combined matching score
        final_score = (
            0.7 * text_similarity +
            0.3 * skill_match
        )
    else:
        skill_match = 0
        final_score = text_similarity

    return {
        "match_score": round(final_score, 2),
        "text_similarity": round(text_similarity, 2),
        "skill_match": round(skill_match, 2),
        "matched_skills": matched_skills,
        "missing_skills": missing_skills
    }
