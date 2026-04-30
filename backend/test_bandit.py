import json
import subprocess

# path = "test_code_secure.py"
path = "backend/test_code_vulnerable.py"

# Запускаем bandit, результат в json
result = subprocess.run(["bandit", "-f", "json", "-q", "-r", path], capture_output=True, text=True)

# Вытаскиваем рузультат 
try:
    data = json.loads(result.stdout)
except json.JSONDecodeError:
    print("Ошибка, Bandit не вернул json. Проверьте, установлен ли он.")    
    data = {}
    
print(f"DEBUG: Найдено уязвимостей: {len(data.get('results', []))}")
# Теперь данные, как словарь
if "results" in data:
    for issue in data["results"]:
        line = issue["line_number"]
        test_id = issue["test_id"]
        msg = issue["issue_text"]
        print(f"[{test_id}] Строка {line}: {msg}")