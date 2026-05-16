import sys
import os
import pandas as pd

BASE_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
LOG_PATH = os.path.join(BASE_DIR, "logs", "error.log")

data = [(1, "A"), (2, "B")]
df = pd.DataFrame(data, columns=["id", "name"])

try:
    result = df[["wrong_column"]]
    print(result)

except Exception as e:
    with open(LOG_PATH, "w", encoding="utf-8") as f:
        f.write(str(e))
    sys.exit(1)
