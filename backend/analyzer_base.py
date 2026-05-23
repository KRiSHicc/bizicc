import abc
from pathlib import Path
from typing import List, Tuple, Dict
from schemas import SASTReportModel, AIResponseModel
from ai_manager import ask_ai

class BaseAnalyzer(abc.ABC):
    @abc.abstractmethod
    def run_linter(self, file_path: Path) -> SASTReportModel:
        """
        Запуск консольной утилиты, чтение stdout и парсинг в SASTReportModel
        """
        pass

    @abc.abstractmethod
    def get_prompt_template(self, target_line_text: str, issue_text: str, vulnerability_type: str, language: str) -> str:
        """
        Генерация специализированного промпта под конкретный язык программирования
        """
        pass

    def start_analyze(
        self, 
        file_path: str, 
        ai_mode: str, 
        api_url: str, 
        api_key: str, 
        ai_model_id: str, 
        language: str
    ) -> Tuple[Dict, List[Dict]]:
        """
        Общий шаблон выполнения анализа (Template Method)
        """
        target = Path(file_path).resolve()
        if not target.exists():
            return {"status": "error", "message": f"Файл {target} не найден"}, []

        # Запускаем линтер и приводим к общему
        report_model = self.run_linter(target)
        if report_model.status == "error":
            return {"status": "error", "message": report_model.error_message}, []

        # Читаем исходный код для извлечения контекста строк
        try:
            with open(target, "r", encoding="utf-8", errors="ignore") as f:
                lines = f.readlines()
        except Exception as e:
            return {"status": "error", "message": f"Не удалось прочитать файл: {str(e)}"}, []

        ai_responses = []

        # Обогащаем каждую находку контекстом ИИ
        for issue in report_model.issues:
            # Защита от выхода за границы файла
            if 1 <= issue.line <= len(lines):
                target_line_text = lines[issue.line - 1]
            else:
                target_line_text = "// Строка не определена"

            # Формируем кастомный языковой промпт
            prompt = self.get_prompt_template(
                target_line_text=target_line_text,
                issue_text=issue.issue_text,
                vulnerability_type=issue.vulnerability_type,
                language=language
            )

            # Запрос в ai_manager
            answer = ask_ai(prompt, ai_mode, api_url, api_key, ai_model_id, language)

            ai_responses.append({
                "line": issue.line,
                "issue": f"[{issue.vulnerability_type}] {issue.issue_text}",
                "explanation": answer
            })

        # Возвращаем сырой словарь отчета (для отладки) и результаты ИИ
        return report_model.model_dump(), ai_responses