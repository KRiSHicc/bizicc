from huggingface_hub import hf_hub_download
import os

# Скрипт лежит в папке models
current_dir = os.path.dirname(os.path.abspath(__file__))

# Параметры по умолчанию для быстрой проверки
DEFAULT_REPO = "Qwen/Qwen2.5-Coder-1.5B-Instruct-GGUF"
DEFAULT_FILE = "qwen2.5-coder-1.5b-instruct-q4_k_m.gguf"

repo_id = input(f"Repo ID (Enter для {DEFAULT_REPO}): ").strip() or DEFAULT_REPO
filename = input(f"Имя файла (Enter для {DEFAULT_FILE}): ").strip() or DEFAULT_FILE

print(f"🚀 Начинаю загрузку одного файла: {filename}...")

try:
    file_path = hf_hub_download(
        repo_id=repo_id,
        filename=filename,
        local_dir=current_dir,
        local_dir_use_symlinks=False
    )
    print(f"✅ Готово! Модель лежит тут: {file_path}")
except Exception as e:
    print(f"❌ Ошибка: {e}")
    print("Убедись, что имя файла на HF совпадает до буквы (включая .gguf)")