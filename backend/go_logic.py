import json
import subprocess
from pathlib import Path
from analyzer_base import BaseAnalyzer
from schemas import SASTReportModel, IssueModel

class GoAnalyzer(BaseAnalyzer):
    def run_linter(self, file_path: Path) -> SASTReportModel:
        try:
            # gosec требует проверки папки или конкретного файла
            result = subprocess.run(
                ["gosec", "-fmt=json", str(file_path)],
                capture_output=True,
                text=True
            )
            
            # gosec возвращает код возврата 1, если найдены уязвимости, поэтому парсим stdout независимо от returncode
            if not result.stdout.strip():
                return SASTReportModel(status="success", issues=[])
                
            raw_json = json.loads(result.stdout)
            issues_list = []
            
            if "Issues" in raw_json:
                for issue in raw_json["Issues"]:
                    # В gosec строки приходят как строки или числа
                    issues_list.append(IssueModel(
                        line=int(issue.get("line", 1)),
                        issue_text=issue.get("details", ""),
                        vulnerability_type=issue.get("rule_id", "Gosec-Rule")
                    ))
            return SASTReportModel(status="success", issues=issues_list)
        except Exception as e:
            return SASTReportModel(status="error", error_message=f"Ошибка Gosec: {str(e)}")

    def get_prompt_template(self, target_line_text: str, issue_text: str, vulnerability_type: str, language: str) -> str:
        if language.lower() == "russian":
            return f"""Проанализируй этот Go (Golang) код на наличие проблем безопасности (инъекции, слабые крипто-алгоритмы, гонки данных).
Строка кода: {target_line_text.strip()}
Отчет утилиты gosec ({vulnerability_type}): {issue_text}

Сформируй свой ответ строго в следующем формате (не меняй метки 'Fix:' и 'Reason:'):
Fix: <исправленный безопасный Go код>
Reason: <пояснение на русском языке, почему текущая конструкция в Go небезопасна>

ВАЖНОЕ ТРЕБОВАНИЕ:
Язык блоков 'Fix' и 'Reason' — строго РУССКИЙ.

Output:
Fix:"""
        else:
            return f"""Analyze this Go source line for security bugs.
Line: {target_line_text.strip()}
Gosec Report ({vulnerability_type}): {issue_text}

Format output:
Fix: <remediated Go code>
Reason: <explanation in English regarding Go runtime/concurrency/security implications>

Output:
Fix:"""