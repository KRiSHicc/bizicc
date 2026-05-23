import re
from openai import OpenAI
from ai_logic import LocalAI

# Инициализируем движок лениво, чтобы не грузить память при старте
local_engine = None

def ask_ai(prompt, mode, url, key, model_name, language="Russian"):
    """
    Отправка промпта в ИИ в зависимости от выбранного режима работы.
    """
    if mode == "local":
        global local_engine
        if local_engine is None:
            local_engine = LocalAI()

        raw_res = local_engine.get_completion(prompt, language)
        # Локальная модель часто путается в формате, берем только Reason
        reason = raw_res.split("Reason:")[-1] if "Reason:" in raw_res else raw_res
        return f"Fix: # Ручное исправление требуется\nReason: {reason.strip()}"
    
    else:
        try:
            # Настройка API клиента под Ollama, LM Studio или внешние сервисы
            api_client = OpenAI(base_url=url, api_key=key or "no-key")

            if language.lower() == "russian":
                system_instruction = (
                    "Ты — эксперт по кибербезопасности. "
                    "Сформируй ответ строго в формате: 'Fix: <код>' и 'Reason: <пояснение>'. "
                    "Ответ внутри секций Fix и Reason должен быть полностью на русском языке."
                )
            else:
                system_instruction = (
                    "You are a security expert. "
                    "Format output strictly as: 'Fix: <code_line>' and 'Reason: <why>'. "
                    "All text must be in English."
                )

            completion = api_client.chat.completions.create(
                model=model_name,
                messages=[
                    {"role": "system", "content": system_instruction},
                    {"role": "user", "content": prompt}
                ],
                temperature=0.1 # Низкая температура для стабильности вывода
            )
            
            ai_content = completion.choices[0].message.content.strip()
            
            # Очищаем ответ от случайных Markdown блоков, которые ломают парсер на клиенте
            ai_content = re.sub(r'```[a-zA-Z]*\n?', '', ai_content).replace('```', '').strip()
            
            return ai_content

        except Exception as e:
            return f"Fix: # Ошибка соединения с API\nReason: {str(e)}"