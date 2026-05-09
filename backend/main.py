# Принимает запросы

from fastapi import FastAPI
from pydantic import BaseModel
import bandit_logic  

app = FastAPI()

class AnalysisRequest(BaseModel):
    file_path: str

@app.post("/analyze")
async def analyze(request: AnalysisRequest):

    # Используем данные из brequest
    report, ai_results = bandit_logic.start_analyze(request.file_path)

    # Возвращаем словарь — FastAPI сам превратит его в JSON
    return {
        "status": "success",
        "raw_report": report, # Весь отчет Bandit
        "prompts": ai_results     # Ответы ИИ
    }