import os
import re
from huggingface_hub import hf_hub_download, list_repo_files

# Глобальный словарь для отслеживания статуса загрузки
download_statuses = {}

def get_repo_quants(repo_id: str):
    """Сканирует репозиторий и возвращает список уникальных квантов"""
    try:
        files = list_repo_files(repo_id=repo_id)
        gguf_files = [f for f in files if f.lower().endswith(".gguf")]
        
        if not gguf_files:
            return []

        quants = set()
        # Регулярка ищет паттерны типа q4_k_m, q8_0, iq3_xxs и т.д.
        pattern = re.compile(r'(i?q\d+_[a-z0-9_]+)', re.IGNORECASE)
        
        for f in gguf_files:
            match = pattern.search(f)
            if match:
                quants.add(match.group(1).lower())
            else:
                # Если регулярка не взяла, но это gguf, попробуем забрать имя файла без расширения
                base = os.path.splitext(f)[0].split("-")[-1].lower()
                if len(base) <= 8:  # Защита от слишком длинных строк
                    quants.add(base)
                    
        return sorted(list(quants))
    except Exception as e:
        print(f"[HF ERROR]: Не удалось получить файлы репозитория: {e}")
        return []

def download_hf_model(repo_id: str, quant_type: str, task_id: str):
    current_dir = os.path.dirname(os.path.abspath(__file__))
    root_dir = os.path.dirname(current_dir)
    models_dir = os.path.join(root_dir, "models")
    os.makedirs(models_dir, exist_ok=True)

    global download_statuses
    download_statuses[task_id] = {"status": "searching", "message": "Ищу файлы в репозитории..."}

    try:
        files = list_repo_files(repo_id=repo_id)
        target_filename = None
        
        # Ищем точное совпадение кванта в имени файла
        for f in files:
            if f.lower().endswith(".gguf") and quant_type.lower() in f.lower():
                target_filename = f
                break
                
        if not target_filename:
            # Фолбэк на случай, если структура странная
            model_name = repo_id.split("/")[-1].lower()
            target_filename = f"{model_name}-{quant_type}.gguf"

        download_statuses[task_id] = {"status": "downloading", "message": f"Скачиваю {target_filename}..."}
        print(f"[HF DOWNLOAD] Началась загрузка файла: {target_filename}")

        file_path = hf_hub_download(
            repo_id=repo_id,
            filename=target_filename,
            local_dir=models_dir,
            local_dir_use_symlinks=False
        )
        
        download_statuses[task_id] = {"status": "completed", "message": f" Успешно скачано в models/"}
        print(f"[HF DOWNLOAD] Загрузка завершена: {file_path}")

    except Exception as e:
        error_msg = f"Ошибка загрузки: {str(e)}"
        download_statuses[task_id] = {"status": "error", "message": error_msg}
        print(f"[HF DOWNLOAD] {error_msg}")