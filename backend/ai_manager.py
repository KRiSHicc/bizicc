from openai import OpenAI
from ai_logic import LocalAI

local_engine = None

def ask_ai(prompt, mode, url, key, model_name):
    # РЕЖИМ ЛОКАЛЬНОЙ МОДЕЛИ (GGUF)
    if mode == "local":
        global local_engine
        if local_engine is None:
            local_engine = LocalAI()
        
        raw_res = local_engine.get_completion(prompt)
        # Режем код, оставляем только теорию
        reason = raw_res.split("Reason:")[-1] if "Reason:" in raw_res else raw_res
        return f"Fix: # Manual fix required\nReason: {reason.strip()}"
    
    # РЕЖИМ API (Ollama, LM Studio, OpenAI)
    else:
        try:
            # Настройка клиента под конкретный URL
            # Для LM Studio: http://localhost:1234/v1
            # Для Ollama: http://localhost:11434/v1
            api_client = OpenAI(base_url=url, api_key=key or "no-key")

            completion = api_client.chat.completions.create(
                model=model_name,
                messages=[
                    {"role": "system", "content": "You are a security expert. Format output: 'Fix: <code_line>' and 'Reason: <why>'."},
                    {"role": "user", "content": prompt}
                ],
                temperature=0.1
            )
            ai_content = completion.choices[0].message.content.strip()
            
            # Отладочный принт в консоль uvicorn, чтобы видеть реальный ответ модели
            print(f"\n[DEBUG AI RESPONSE for model {model_name}]:\n{ai_content}\n")
            
            # Убираем markdown-подсветку, если модель её всё-таки навалила
            ai_content = ai_content.replace("```python", "").replace("```", "").strip()
            return ai_content

        except Exception as e:
            print(f"[API ERROR]: {str(e)}")
            return f"Fix: # API Connection Error\nReason: {str(e)}"