import json
import subprocess
from pathlib import Path
from analyzer_base import BaseAnalyzer
from schemas import SASTReportModel, IssueModel

class JsAnalyzer(BaseAnalyzer):
    def run_linter(self, file_path: Path) -> SASTReportModel:
        try:
            # Запускаем eslint с json-форматированием
            result = subprocess.run(
                ["npx", "eslint", str(file_path), "-f", "json"],
                capture_output=True,
                text=True
            )
            
            stdout_content = result.stdout.strip()
            if not stdout_content:
                return SASTReportModel(status="success", issues=[])

            raw_json = json.loads(stdout_content)
            issues_list = []
            
            # ESLint возвращает массив отчетов по файлам
            for file_report in raw_json:
                if "messages" in file_report:
                    for msg in file_report["messages"]:
                        # Фильтруем или собираем все правила (включая security-плагин)
                        rule_id = msg.get("ruleId", "ESLint-Core")
                        issues_list.append(IssueModel(
                            line=msg.get("line", 1),
                            issue_text=msg.get("message", ""),
                            vulnerability_type=rule_id
                        ))
            return SASTReportModel(status="success", issues=issues_list)
        except Exception as e:
            return SASTReportModel(status="error", error_message=f"Ошибка ESLint: {str(e)}")

    def get_prompt_template(self, target_line_text: str, issue_text: str, vulnerability_type: str, language: str) -> str:
        if language.lower() == "russian":
            return f"""Проанализируй этот JavaScript/TypeScript код на наличие уязвимостей (XSS, Prototype Pollution, eval, unsafe regex).
Строка кода: {target_line_text.strip()}
Плагин eslint-plugin-security ({vulnerability_type}): {issue_text}

Сформируй свой ответ строго в следующем формате (не меняй метки 'Fix:' и 'Reason:'):
Fix: <безопасный JS/TS код>
Reason: <пояснение на русском языке, чем опасна конструкция в экосистеме Node.js/клиентского JS>

ВАЖНОЕ ТРЕБОВАНИЕ:
Пиши строго на РУССКОМ языке внутри 'Fix' и 'Reason'.

Output:
Fix:"""
        else:
            return f"""Analyze this JavaScript/TypeScript source code line.
Line: {target_line_text.strip()}
ESLint Security Rule ({vulnerability_type}): {issue_text}

Format output:
Fix: <compliant secure JS/TS code snippet>
Reason: <security explanation in English>

Output:
Fix:"""