import uuid
import os
from fastapi import FastAPI, BackgroundTasks, HTTPException
from pydantic import BaseModel
import download_model

# Импорт анализаторов
from bandit_logic import BanditAnalyzer
from cpp_logic import CppAnalyzer
from go_logic import GoAnalyzer
from js_logic import JsAnalyzer

app = FastAPI(title="BIZICC API", description="Local-first AI SAST Backend")

# Словарь поддерживаемых языков и соответствующих им анализаторов
ANALYZER_STRATEGIES = {
    ".py": BanditAnalyzer,
    ".cpp": CppAnalyzer,
    ".cc": CppAnalyzer,
    ".c": CppAnalyzer,
    ".h": CppAnalyzer,
    ".hpp": CppAnalyzer,
    ".go": GoAnalyzer,
    ".js": JsAnalyzer,
    ".jsx": JsAnalyzer,
    ".ts": JsAnalyzer,
    ".tsx": JsAnalyzer,
}

class QuantsRequest(BaseModel):
    repo_id: str

class DownloadRequest(BaseModel):
    repo_id: str
    quant_type: str

class AnalysisRequest(BaseModel):
    file_path: str
    ai_mode: str = "local"
    api_url: str = "http://127.0.0.1:11434/v1"
    api_key: str = ""
    ai_model_id: str = "gemini-3.1-flash-lite"
    language: str = "Russian"

@app.post("/analyze")
async def analyze(request: AnalysisRequest):
    """
    Основной эндпоинт для статического анализа файла и последующей проверки через ИИ.
    """
    file_path = request.file_path
    _, ext = os.path.splitext(file_path.lower())

    analyzer_class = ANALYZER_STRATEGIES.get(ext)
    if not analyzer_class:
        raise HTTPException(
            status_code=400, 
            detail=f"Расширение файла '{ext}' не поддерживается сканером BIZICC."
        )

    try:
        analyzer_instance = analyzer_class()

        # Наш конвейер: linter -> parsing -> AI 
        report, ai_results = analyzer_instance.start_analyze(
            file_path=request.file_path,
            ai_mode=request.ai_mode,
            api_url=request.api_url,
            api_key=request.api_key,
            ai_model_id=request.ai_model_id,
            language=request.language
        )

        if isinstance(report, dict) and report.get("status") == "error":
            error_msg = report.get("message") or "Внутренняя ошибка при работе линтера"
            raise HTTPException(status_code=500, detail=error_msg)

        return {
            "status": "success",
            "raw_report": report,
            "prompts": ai_results 
        }

    except HTTPException as http_err:
        raise http_err
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Критический сбой конвейера анализа: {str(e)}")

@app.post("/get_quants")
async def get_quants(request: QuantsRequest):
    """
    Получение списка доступных GGUF квантов из репозитория HuggingFace.
    """
    quants = download_model.get_repo_quants(request.repo_id)
    if not quants:
        raise HTTPException(status_code=404, detail="GGUF файлы или кванты не найдены в репозитории")
    return {"quants": quants}

@app.post("/download_model")
async def start_download(request: DownloadRequest, background_tasks: BackgroundTasks):
    """
    Асинхронный запуск загрузки модели. Возвращает task_id для отслеживания.
    """
    task_id = str(uuid.uuid4())
    background_tasks.add_task(
        download_model.download_hf_model, 
        request.repo_id, 
        request.quant_type,
        task_id
    )
    return {"status": "started", "task_id": task_id}

@app.get("/download_status/{task_id}")
async def get_download_status(task_id: str):
    """
    Полллинг статуса загрузки модели.
    """
    status = download_model.download_statuses.get(task_id)
    if not status:
        return {"status": "unknown", "message": "Задача не найдена"}
    return status