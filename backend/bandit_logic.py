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

def get_promt(lines, bandit_issue):
    # Превращаем список в строку
    code_snipet = "".join(lines)

    # С пояснением как использовать
    # promt_start = "Role: You are a Senior Security Engineer. Task: Analyze the provided code snippet flagged by Bandit. Format: Fix: Provide a corrected code snippet. Reason: A one-sentence explanation of the vulnerability. Exploit: A brief description of how an attacker could leverage this. Constraint: Keep the response extremely concise. Code Snippet:"
    promt_start = "Role: You are a Senior Security Engineer. Task: Analyze the provided code snippet flagged by Bandit. Format: Fix: Provide a corrected code snippet. Reason: A one-sentence explanation of the vulnerability. Code Snippet:"
    promt_midl = "Bandit Issue:"

    # Собираем результат
    return f"{promt_start}\n{code_snipet}\n{promt_midl} {bandit_issue}" 

def start_analyze(path_to_test):
    # path_to_test = "test_code_secure.py"
    # path_to_test = "backend/test_code_vulnerable.py"

    report = run_sast_analysis(path_to_test)

    # Если Bandit вернул ошибку, сразу выходим
    if "error" in report:
        return report, []

    print(f"DEBUG: Найдено уязвимостей: {len(report.get('results', []))}")
    with open(path_to_test, "r") as f:
                lines = f.readlines()
                
    ai_responses = []
    # Теперь данные, как словарь
    if "results" in report:
        for issue in report["results"]:
            line = issue["line_number"]
            msg = issue["issue_text"]

            # Берем окрестность строк, чтобы ии понимал контекст
            # Bandit считает с 1, массив идет с 0
            start = max(0, line - 4)
            end = line + 3
            target_lines = lines[start:end]

            # Созданием промта для ИИ
            promt = get_promt(target_lines, msg)

            # Отправляем в ии
            print(f"--- Анализируем уязвимость на строке {line} через AI... ---")
            answer = ask_ai(promt)

            # Сохраняем результат
            ai_responses.append({
                "line": line,
                "issue": msg,
                "explanation": answer
            })
    
    return report, ai_responses
            
