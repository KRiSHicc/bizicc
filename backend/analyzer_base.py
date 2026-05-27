import abc
from concurrent.futures import ThreadPoolExecutor # Для паралельных запросов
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
        Для API параллельно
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

        # Функция-воркер для обработки одной конкретной находки
        def process_single_issue(issue):
            if 1 <= issue.line <= len(lines):
                target_line_text = lines[issue.line - 1]
            else:
                target_line_text = "// Строка не определена"

            prompt = self.get_prompt_template(
                target_line_text=target_line_text,
                issue_text=issue.issue_text,
                vulnerability_type=issue.vulnerability_type,
                language=language
            )

            # Выполняем сетевой или локальный запрос к ИИ
            answer = ask_ai(prompt, ai_mode, api_url, api_key, ai_model_id, language)

            return {
                "line": issue.line,
                "issue": f"[{issue.vulnerability_type}] {issue.issue_text}",
                "explanation": answer
            }

        # Сетевое API обрабатываем параллельно, локальные — полседовательно
        is_cloud_api = ai_mode not in ["local", "ollama"]

        if is_cloud_api and report_model.issues:
            # Ограничиваем пул максимум 10 одновременными потоками, чтобы не ловить лимиты (Rate Limits)
            max_workers = min(len(report_model.issues), 10)
            
            with ThreadPoolExecutor(max_workers=max_workers) as executor:
                # Запускаем все задачи в потоках параллельно
                results = executor.map(process_single_issue, report_model.issues)
                ai_responses = list(results)
        else:
            # Для local и ollama оставляем безопасный последовательный перебор
            for issue in report_model.issues:
                result = process_single_issue(issue)
                ai_responses.append(result)

        # Сортируем результаты по номеру строки, так как при параллельной обработке порядок может нарушиться
        ai_responses.sort(key=lambda x: x["line"])

        return {"status": "success", "message": "Анализ успешно завершен"}, ai_responses