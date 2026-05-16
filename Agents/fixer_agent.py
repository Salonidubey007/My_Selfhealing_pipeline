import google.generativeai as genai
import os
import re
from dotenv import load_dotenv

load_dotenv()
genai.configure(api_key=os.getenv("GEMINI_API_KEY"))

model = genai.GenerativeModel("gemini-1.5-pro")


def strip_markdown(code):
    code = code.strip()
    code = re.sub(r"^```[a-zA-Z]*\n?", "", code)
    code = re.sub(r"```$", "", code)
    return code.strip()


def fix_code(error_logs, broken_code, context=""):
    error_text = "\n".join(error_logs)
    prompt = f"""You are a Python expert. Fix the following Python script.

ERROR:
{error_text}

SIMILAR ISSUE AND FIX:
{context}

BROKEN CODE:
{broken_code}

Rules:
- Return ONLY the corrected Python code
- Do NOT wrap in markdown or code blocks
- Do NOT add any explanation or comments
- Preserve the original script structure and imports
"""
    response = model.generate_content(prompt)
    return strip_markdown(response.text)


def run_fixer(error_logs, file_path, context=""):
    with open(file_path, "r", encoding="utf-8") as f:
        code = f.read()
    fixed_code = fix_code(error_logs, code, context)
    with open(file_path, "w", encoding="utf-8") as f:
        f.write(fixed_code)
