
import os
import pandas as pd
from google import genai
from google.genai import types
from pypdf import PdfReader

# --------------------------------
# 1. Gemini Configuration
# --------------------------------

API_KEY = os.getenv("GEMINI_API_KEY")

if not API_KEY:
    raise ValueError("Please configure GEMINI_API_KEY")

client = genai.Client(api_key=API_KEY)

MODEL = "gemini-3.5-flash-lite"


# --------------------------------
# 2. Sample Job Dataset
# --------------------------------

jobs = [
    {
        "role": "Python Developer",
        "company": "TechNova",
        "skills": ["Python", "SQL", "Flask", "Git"]
    },
    {
        "role": "Frontend Developer",
        "company": "WebSphere",
        "skills": ["HTML", "CSS", "JavaScript", "React"]
    },
    {
        "role": "Data Analyst",
        "company": "DataWorks",
        "skills": ["Python", "SQL", "Excel", "Power BI"]
    },
    {
        "role": "MERN Developer",
        "company": "CodeCraft",
        "skills": [
            "HTML", "CSS", "JavaScript",
            "React", "Node.js", "MongoDB"
        ]
    }
]

jobs_df = pd.DataFrame(jobs)


# --------------------------------
# 3. Resume Skill Analysis
# --------------------------------

SKILLS = [
    "Python", "Java", "C++", "JavaScript",
    "HTML", "CSS", "React", "Node.js",
    "MongoDB", "SQL", "Flask", "Django",
    "Excel", "Power BI", "Machine Learning",
    "Git", "FastAPI"
]


def analyse_resume(resume_text):
    text = resume_text.lower()

    found = [
        skill for skill in SKILLS
        if skill.lower() in text
    ]

    return {
        "extracted_skills": found,
        "total_skills_found": len(found)
    }


# --------------------------------
# 4. Job Matching
# --------------------------------

def match_jobs(resume_text):
    student_skills = set(
        analyse_resume(resume_text)["extracted_skills"]
    )

    results = []

    for _, job in jobs_df.iterrows():
        required = set(job["skills"])

        matching = student_skills & required
        missing = required - student_skills

        score = round(
            len(matching) / len(required) * 100
        )

        results.append({
            "role": job["role"],
            "company": job["company"],
            "match_percentage": score,
            "matching_skills": list(matching),
            "missing_skills": list(missing)
        })

    return sorted(
        results,
        key=lambda x: x["match_percentage"],
        reverse=True
    )


# --------------------------------
# 5. Interview Questions
# --------------------------------

def generate_interview_questions(role):
    prompt = f"""
    Generate five interview questions for a BCA fresher
    applying for the role of {role}.

    Include:
    1. Two technical questions
    2. One programming question
    3. One scenario-based question
    4. One HR question
    """

    response = client.models.generate_content(
        model=MODEL,
        contents=prompt
    )

    return response.text


# --------------------------------
# 6. Study Plan
# --------------------------------

def create_study_plan(missing_skills, role):
    prompt = f"""
    Create a 30-day learning roadmap for a student
    targeting the role of {role}.

    Missing skills: {missing_skills}

    Divide the plan into four weeks.
    Include practical exercises and a mini project.
    """

    response = client.models.generate_content(
        model=MODEL,
        contents=prompt
    )

    return response.text


# --------------------------------
# 7. Tool Execution
# --------------------------------

def execute_tool(name, args):

    if name == "analyse_resume":
        return analyse_resume(args["resume_text"])

    elif name == "match_jobs":
        return match_jobs(args["resume_text"])

    elif name == "generate_interview_questions":
        return generate_interview_questions(args["role"])

    elif name == "create_study_plan":
        return create_study_plan(
            args["missing_skills"],
            args["role"]
        )

    return {"error": "Unknown tool"}


# --------------------------------
# 8. Gemini Function Declarations
# --------------------------------

tool_declarations = [
    {
        "name": "analyse_resume",
        "description": "Analyse resume and extract skills.",
        "parameters": {
            "type": "OBJECT",
            "properties": {
                "resume_text": {"type": "STRING"}
            },
            "required": ["resume_text"]
        }
    },
    {
        "name": "match_jobs",
        "description": "Match resume skills with sample jobs.",
        "parameters": {
            "type": "OBJECT",
            "properties": {
                "resume_text": {"type": "STRING"}
            },
            "required": ["resume_text"]
        }
    },
    {
        "name": "generate_interview_questions",
        "description": "Generate interview questions for a role.",
        "parameters": {
            "type": "OBJECT",
            "properties": {
                "role": {"type": "STRING"}
            },
            "required": ["role"]
        }
    },
    {
        "name": "create_study_plan",
        "description": "Create a personalised study plan.",
        "parameters": {
            "type": "OBJECT",
            "properties": {
                "missing_skills": {"type": "STRING"},
                "role": {"type": "STRING"}
            },
            "required": ["missing_skills", "role"]
        }
    }
]

agent_tools = [
    types.Tool(
        function_declarations=[
            types.FunctionDeclaration(**tool)
            for tool in tool_declarations
        ]
    )
]


# --------------------------------
# 9. AI Agent Loop
# --------------------------------

def run_agent(user_message, resume_text=""):

    contents = [
        f"""
        You are an AI Placement Copilot for BCA students.

        Help with:
        - Resume analysis
        - Career recommendations
        - Job matching
        - Interview preparation
        - Learning roadmaps

        Use available tools whenever required.

        Resume content:
        {resume_text}

        Student request:
        {user_message}

        Important:
        - Never invent real job vacancies.
        - The job dataset contains sample records only.
        - Give clear explanations suitable for freshers.
        """
    ]

    for step in range(5):

        response = client.models.generate_content(
            model=MODEL,
            contents=contents,
            config=types.GenerateContentConfig(
                tools=agent_tools,
                temperature=0.2
            )
        )

        function_calls = response.function_calls

        if not function_calls:
            return response.text or "No response generated."

        contents.append(response.candidates[0].content)

        function_responses = []

        for call in function_calls:
            result = execute_tool(
                call.name,
                dict(call.args)
            )

            function_responses.append(
                types.Part.from_function_response(
                    name=call.name,
                    response={"result": result}
                )
            )

        contents.append(
            types.Content(
                role="user",
                parts=function_responses
            )
        )

    return "Agent reached its maximum tool-call limit."
