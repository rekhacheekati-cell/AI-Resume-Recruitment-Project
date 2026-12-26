
import re

SKILLS = [
    "Python",
    "Java",
    "C++",
    "SQL",
    "Machine Learning",
    "Deep Learning",
    "Data Science",
    "Artificial Intelligence",
    "HTML",
    "CSS",
    "JavaScript",
    "React",
    "Django",
    "Flask",
    "TensorFlow",
    "PyTorch",
    "NLP",
    "Data Analysis",
    "Excel",
    "Power BI",
    "AWS",
    "Cloud Computing",
    "Git",
    "Communication",
    "Problem Solving"
]


def extract_skills(text):
    found_skills = []

    for skill in SKILLS:
        pattern = r"\b" + re.escape(skill) + r"\b"

        if re.search(pattern, text, re.IGNORECASE):
            found_skills.append(skill)

    return found_skills
