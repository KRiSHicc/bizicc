# Готовит данные

import json
import subprocess
from pathlib import Path
from ai_manager import ask_ai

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

def get_promt(target_line_text, bandit_issue):
    return f"""Your task: Rewrite the following Python line to remove the Bandit security vulnerability.

Vulnerable Line: {target_line_text.strip()}
Bandit Issue: {bandit_issue}

RULES:
- For SQL (B608): Use '?' or '%s' placeholders. Example: execute("... WHERE id = ?", (val,))
- For Command Injection (B602/B605): ALWAYS use 'subprocess.run(["cmd", "arg"])'. NEVER use os.system.
- For Hardcoded Passwords (B105): Use 'os.getenv("SECRET_NAME")'.
- For Weak Hash (B303): Use 'hashlib.sha256'.
- For Pickle (B301): Use 'json.loads' or add '# nosec' if change is impossible.
- ONLY output the fixed code and a short reason.

Fix:
Reason:"""

def start_analyze(path_to_test):
    report = run_sast_analysis(path_to_test)

    if "error" in report:
        return report, []

    with open(path_to_test, "r") as f:
        lines = f.readlines()
                
    ai_responses = []
    
    if "results" in report:
        for issue in report["results"]:
            line = issue["line_number"]
            msg = issue["issue_text"]
            
            # Берем текст конкретной строки
            target_line_text = lines[line - 1] 
            
            # Формируем промпт для ИИ
            prompt = get_promt(target_line_text, msg)

            # Получаем ответ от локальной модели через ai_manager
            answer = ask_ai(prompt)
            
            # Возвращаем старый добрый формат объекта
            ai_responses.append({
                "line": line,
                "issue": msg,
                "explanation": answer
            })
            
    return report, ai_responses
            
