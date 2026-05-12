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
    return f"""Task: Fix the Python security vulnerability in the provided code line.
Vulnerable code: {target_line_text.strip()}
Issue: {bandit_issue}

Instructions:
- Provide a secure version of the code.
- If multiple lines are needed, use \\n for newlines.
- Keep the logic identical, only remove the security flaw.
- Your output must follow the format: 'Fix: <code_here>' then 'Reason: <explanation_here>'.

Example:
Fix: cursor.execute("SELECT * FROM users WHERE id = ?", (user_id,))
Reason: Use parameterized queries to prevent SQL injection.

Output:
Fix:"""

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
            
