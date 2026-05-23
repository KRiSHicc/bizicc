from pydantic import BaseModel
from typing import List, Optional, Any

class IssueModel(BaseModel):
    """
    Унифицированная модель уязвимости, передаваемая в ИИ и на фронтенд
    """
    line: int
    issue_text: str
    vulnerability_type: str

class SASTReportModel(BaseModel):
    """
    Единый формат отчета линтера после парсинга
    """
    status: str  # "success" или "error"
    error_message: Optional[str] = None
    issues: List[IssueModel] = []

class AIResponseModel(BaseModel):
    """
    Формат ответа для VS Code
    """
    line: int
    issue: str
    explanation: str