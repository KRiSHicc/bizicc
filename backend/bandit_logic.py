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
    return f"""Analyze this Python code for security issues.
Line: {target_line_text.strip()}
Bandit Report: {bandit_issue}

Format your response exactly like this:
Fix: <suggested change or placeholder>
Reason: <short explanation why this is dangerous>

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
            
def get_completion(self, prompt):
        # Меняем системный промпт, чтобы он не требовал код
        formatted_prompt = f"<|im_start|>system\nYou are a security expert. Explain the vulnerability briefly. Do not write code in the 'Fix' section, just say 'Manual fix required'.<|im_end|>\n<|im_start|>user\n{prompt}<|im_end|>\n<|im_start|>assistant\n"
        
        response = self.llm(
            formatted_prompt,
            max_tokens=256,
            temperature=0.7, # Чуть больше креативности для текста объяснения
            stop=["<|im_end|>"],
            echo=False
        )
        return response["choices"][0]["text"].strip()
