
import re
import spacy

nlp = spacy.load("en_core_web_sm")

SKILLS_TO_IGNORE = {
    "python", "java", "javascript", "sql", "c++",
    "machine learning", "deep learning",
    "data science", "artificial intelligence",
    "html", "css", "react", "django", "flask",
    "tensorflow", "pytorch", "nlp"
}


def extract_candidate_info(text):

    # Extract email
    email_pattern = r'[\w.+-]+@[\w.-]+\.[A-Za-z]{2,}'
    email_match = re.search(email_pattern, text)
    email = email_match.group(0) if email_match else "Not found"

    # Extract phone number
    phone_pattern = r'\+?\d[\d\s().-]{7,}\d'
    phone_match = re.search(phone_pattern, text)
    phone = phone_match.group(0) if phone_match else "Not found"

    # Extract name from the beginning of the resume
    name = "Not found"

    lines = [
        line.strip()
        for line in text.splitlines()
        if line.strip()
    ]

    for line in lines[:10]:

        candidate = re.sub(r'[^A-Za-z\s]', '', line).strip()
        words = candidate.split()

        if 2 <= len(words) <= 4:
            if candidate.lower() not in SKILLS_TO_IGNORE:
                if all(word.isalpha() for word in words):
                    name = candidate.title()
                    break

    # Use spaCy as a fallback
    if name == "Not found":
        doc = nlp(text[:10000])

        for entity in doc.ents:
            if entity.label_ == "PERSON":
                if entity.text.lower() not in SKILLS_TO_IGNORE:
                    name = entity.text
                    break

    return {
        "name": name,
        "email": email,
        "phone": phone
    }
