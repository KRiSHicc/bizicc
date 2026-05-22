# Принимает запросы

import uuid
from fastapi import FastAPI, BackgroundTasks, HTTPException
from pydantic import BaseModel
import bandit_logic  
import download_model

app = FastAPI()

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
    ai_model_id: str = "gpt-4o-mini"
    language: str = "Russian"

@app.post("/analyze")
async def analyze(request: AnalysisRequest):
    # Страховочная проверка: если режим выбран сетевой, а URL пустой или дефолтный локальный
    mode = request.ai_mode
    url = request.api_url
    
    print(f"\n[FASTAPI] Принят запрос на анализ!")
    print(f"-> Режим: {mode}")
    print(f"-> URL API: {url}")
    print(f"-> ID Модели: {request.ai_model_id}\n")
    print(f"-> ВЫБРАННЫЙ ЯЗЫК В ЗАПРОСЕ: '{request.language}'")

    # Передаем настройки в логику анализа
    report, ai_results = bandit_logic.start_analyze(
        request.file_path, 
        request.ai_mode, 
        request.api_url, 
        request.api_key,
        request.ai_model_id,
        request.language
    )
    return {
        "status": "success",
        "raw_report": report,
        "prompts": ai_results
    }

@app.post("/get_quants")
async def get_quants(request: QuantsRequest):
    quants = download_model.get_repo_quants(request.repo_id)
    if not quants:
        raise HTTPException(status_code=404, detail="GGUF файлы или кванты не найдены в репозитории")
    return {"quants": quants}

@app.post("/download_model")
async def start_download(request: DownloadRequest, background_tasks: BackgroundTasks):
    task_id = str(uuid.uuid4()) # Генерируем уникальный ID таски
    
    background_tasks.add_task(
        download_model.download_hf_model, 
        request.repo_id, 
        request.quant_type,
        task_id
    )
    return {"status": "started", "task_id": task_id}

@app.get("/download_status/{task_id}")
async def get_download_status(task_id: str):
    status = download_model.download_statuses.get(task_id)
    if not status:
        return {"status": "unknown", "message": "Задача не найдена"}
    return status