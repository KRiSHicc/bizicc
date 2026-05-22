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

def get_promt(target_line_text, bandit_issue, language="Russian"):
    if language.lower() == "russian":
        return f"""Проанализируй этот Python код на наличие уязвимостей безопасности.
Строка кода: {target_line_text.strip()}
Отчет утилиты Bandit: {bandit_issue}

Сформируй свой ответ строго в следующем формате (не меняй метки 'Fix:' и 'Reason:'):
Fix: <предлагаемое исправление, кусок безопасного кода или комментарий>
Reason: <краткое и понятное пояснение на русском языке, почему текущий код опасен и к чему это может привести>

ВАЖНОЕ ТРЕБОВАНИЕ:
Текст внутри блоков 'Fix' и 'Reason' должен быть написан исключительно на РУССКОМ языке.

Output:
Fix:"""
    else:
        # Оставляем английский вариант, если выбрано English
        return f"""Analyze this Python code for security issues.
Line: {target_line_text.strip()}
Bandit Report: {bandit_issue}

Format your response exactly like this:
Fix: <suggested change or placeholder>
Reason: <short explanation why this is dangerous>

CRITICAL DIRECTION:
You must write the text inside the 'Fix' and 'Reason' sections strictly in English language.

Output:
Fix:"""

def start_analyze(path_to_test, ai_mode="local", api_url="", api_key="", ai_model_id="gpt-4o-mini", language="Russian"):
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
            
            target_line_text = lines[line - 1] 
            prompt = get_promt(target_line_text, msg, language)

            # Передаем настройки в ai_manager
            answer = ask_ai(prompt, ai_mode, api_url, api_key, ai_model_id, language)
            
            ai_responses.append({
                "line": line,
                "issue": msg,
                "explanation": answer
            })
            
    return report, ai_responses
            
def get_completion(self, prompt, language="Russian"):
        formatted_prompt = f"<|im_start|>system\nYou are a security expert. Explain the vulnerability briefly in {language} language. Do not write code in the 'Fix' section, just say 'Manual fix required' in {language}.<|im_end|>\n<|im_start|>user\n{prompt}<|im_end|>\n<|im_start|>assistant\n"
        
        response = self.llm(
            formatted_prompt,
            max_tokens=256,
            temperature=0.1, 
            stop=["<|im_end|>"],
            echo=False
        )
        return response["choices"][0]["text"].strip()
