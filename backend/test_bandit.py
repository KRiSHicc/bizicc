import json
import subprocess
from pathlib import Path

def run_sast_analysis(file_path):
    # Переделываем пути под ОС
    target = Path(file_path).resolve()

    if not target.exists():
        return {"error": f"Файл {target} не найден"}

    # Запускаем Bandit
    result = subprocess.run(
        ["bandit", "-f", "json", "-q", str(target)],
        capture_output=True,
        text=True
    )
    
    return json.loads(result.stdout)

# path_to_test = "test_code_secure.py"
path_to_test = "backend/test_code_vulnerable.py"

report = run_sast_analysis(path_to_test)


print(f"DEBUG: Найдено уязвимостей: {len(report.get('results', []))}")
with open(path_to_test, "r") as f:
            lines = f.readlines()
            
# Теперь данные, как словарь
if "results" in report:
    for issue in report["results"]:
        line = issue["line_number"]
        test_id = issue["test_id"]
        msg = issue["issue_text"]
        print(f"[{test_id}] Строка {line}: {msg}")
        # Берем окрестность строк, чтобы ии понимал контекст
        # Bandit считает с 1, массив идет с 0
        start = max(0, line - 4)
        end = line + 3
        target_lines = lines[start:end]
        separator = "-" * 40
        print(separator)
        print("".join(target_lines).strip(), "\n")
        print(separator)
        