# Принимает запросы

from fastapi import FastAPI
from pydantic import BaseModel
import bandit_logic  

app = FastAPI()

class AnalysisRequest(BaseModel):
    file_path: str
    ai_mode: str = "local"
    api_url: str = "http://127.0.0.1:11434/v1"
    api_key: str = ""
    ai_model_id: str = "gpt-4o-mini"

@app.post("/analyze")
async def analyze(request: AnalysisRequest):
    # Страховочная проверка: если режим выбран сетевой, а URL пустой или дефолтный локальный
    mode = request.ai_mode
    url = request.api_url
    
    print(f"\n[FASTAPI] Принят запрос на анализ!")
    print(f"-> Режим: {mode}")
    print(f"-> URL API: {url}")
    print(f"-> ID Модели: {request.ai_model_id}\n")

    # Передаем настройки в логику анализа
    report, ai_results = bandit_logic.start_analyze(
        request.file_path, 
        request.ai_mode, 
        request.api_url, 
        request.api_key,
        request.ai_model_id
    )
    return {
        "status": "success",
        "raw_report": report,
        "prompts": ai_results
    }