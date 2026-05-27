import subprocess
from pathlib import Path
import re
from analyzer_base import BaseAnalyzer
from schemas import SASTReportModel, IssueModel

class CppAnalyzer(BaseAnalyzer):
    def run_linter(self, file_path: Path) -> SASTReportModel:
        try:
            # Запускаем flawfinder. Флаг --singleline выдает одну строку на одну ошибку
            result = subprocess.run(
                ["flawfinder", "--singleline", "--quiet", str(file_path)],
                capture_output=True,
                text=True,
                encoding="utf-8",
                errors="ignore"
            )
            
            issues_list = []
            # Паттерн парсинга вывода flawfinder: путь:строка:  [категория] (тип) описание
            pattern = re.compile(r'.*?:(\d+):\s+\[\d+\]\s+\((.*?)\)\s+(.*)')
            
            for line in result.stdout.splitlines():
                match = pattern.match(line)
                if match:
                    line_num = int(match.group(1))
                    vuln_type = match.group(2)
                    description = match.group(3)
                    
                    issues_list.append(IssueModel(
                        line=line_num,
                        issue_text=description,
                        vulnerability_type=f"Flawfinder-{vuln_type}"
                    ))
                    
            return SASTReportModel(status="success", issues=issues_list)

        except FileNotFoundError:
            # Ловим ситуацию, когда утилиты нет в PATH
            return SASTReportModel(
                status="error", 
                error_message="Сканер 'flawfinder' не найден в системе. Установите его: 'pip install flawfinder' или 'sudo apt install flawfinder'"
            )
        except Exception as e:
            return SASTReportModel(status="error", error_message=f"Ошибка Flawfinder: {str(e)}")

    def get_prompt_template(self, target_line_text: str, issue_text: str, vulnerability_type: str, language: str) -> str:
        if language.lower() == "russian":
            return f"""Проанализируй этот код C/C++ на уязвимости управления памятью, переполнения буфера или утечки данных.
Строка кода: {target_line_text.strip()}
Анализатор Flawfinder ({vulnerability_type}): {issue_text}

Сформируй свой ответ строго в следующем формате (не меняй метки 'Fix:' и 'Reason:'):
Fix: <безопасный вариант кода на C/C++ или комментарий>
Reason: <пояснение на русском языке: риски переполнения, порчи памяти или уязвимости функции>

ВАЖНОЕ ТРЕБОВАНИЕ:
Ответ внутри блоков 'Fix' и 'Reason' должен быть полностью на РУССКОМ языке.

Output:
Fix:"""
        else:
            return f"""Analyze this C/C++ code line for memory safety, buffer overflows or security defects.
Line: {target_line_text.strip()}
Flawfinder Alert ({vulnerability_type}): {issue_text}

Format output:
Fix: <secure C/C++ replacement code>
Reason: <English breakdown of memory implications or risks>

Output:
Fix:"""