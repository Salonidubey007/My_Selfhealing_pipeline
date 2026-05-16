import os
import subprocess
from Agents.monitor_agent import check_failure
from Agents.fixer_agent import run_fixer
from Rag.rag_retriever import retrieve_similar

print("🚀 Running pipeline...")

subprocess.run(["python", "Scripts/pipeline.py"], check=False)

logs = check_failure()

if logs:
    print("🔧 Fixing with AI...")
    error_text = " ".join(logs)
    context = retrieve_similar(error_text)
    run_fixer(logs, "Scripts/pipeline.py", context)
    print("🔁 Re-running pipeline...")
    try:
        os.remove("logs/error.log")
    except FileNotFoundError:
        pass
    subprocess.run(["python", "Scripts/pipeline.py"], check=False)
else:
    print("✅ Pipeline successful")
