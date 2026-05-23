import json
import subprocess
from pathlib import Path
from analyzer_base import BaseAnalyzer
from schemas import SASTReportModel, IssueModel

class BanditAnalyzer(BaseAnalyzer):
    def run_linter(self, file_path: Path) -> SASTReportModel:
        try:
            result = subprocess.run(
                ["bandit", "-f", "json", "-q", str(file_path)],
                capture_output=True,
                text=True
            )
            # Если файл пустой или Bandit ничего не вывел
            if not result.stdout.strip():
                return SASTReportModel(status="success", issues=[])
                
            raw_json = json.loads(result.stdout)
            issues_list = []
            
            if "results" in raw_json:
                for issue in raw_json["results"]:
                    issues_list.append(IssueModel(
                        line=issue.get("line_number", 1),
                        issue_text=issue.get("issue_text", ""),
                        vulnerability_type=issue.get("test_id", "Unknown-Bandit")
                    ))
            return SASTReportModel(status="success", issues=issues_list)
            
        except Exception as e:
            return SASTReportModel(status="error", error_message=f"Ошибка Bandit: {str(e)}")

    def get_prompt_template(self, target_line_text: str, issue_text: str, vulnerability_type: str, language: str) -> str:
        if language.lower() == "russian":
            return f"""Проанализируй этот Python код на наличие уязвимостей безопасности.
Строка кода: {target_line_text.strip()}
Отчет утилиты Bandit ({vulnerability_type}): {issue_text}

Сформируй свой ответ строго в следующем формате (не меняй метки 'Fix:' и 'Reason:'):
Fix: <предлагаемое исправление, кусок безопасного Python-кода или комментарий>
Reason: <краткое и понятное пояснение на русском языке, почему текущий код опасен и к чему это может привести>

ВАЖНОЕ ТРЕБОВАНИЕ:
Текст внутри блоков 'Fix' и 'Reason' должен быть написан исключительно на РУССКОМ языке.

Output:
Fix:"""
        else:
            return f"""Analyze this Python code for security issues.
Line: {target_line_text.strip()}
Bandit Report ({vulnerability_type}): {issue_text}

Format your response exactly like this:
Fix: <suggested Python code change or placeholder>
Reason: <short explanation in English why this is dangerous>

CRITICAL DIRECTION:
You must write the text inside the 'Fix' and 'Reason' sections strictly in English language.

Output:
Fix:"""