from ai_logic import LocalAI

# Флаг режима (пока хардкод, потом вынесем в настройки)
USE_FULL_FIX = False 

ai_engine = LocalAI()

def ask_ai(prompt):
    try:
        content = ai_engine.get_completion(prompt)
        
        # Разделяем ответ на Fix и Reason
        # Нам нужно убедиться, что Fix пустой или содержит заглушку,
        # которая не будет применяться как код.
        
        if not USE_FULL_FIX:
            # Ищем где начинается причина
            if "Reason:" in content:
                reason_part = content.split("Reason:")[-1].strip()
                # Возвращаем формат, где Fix пустой. 
                # Важно: если после 'Fix:' ничего нет, регулярка в TS может не сработать,
                # поэтому пишем комментарий, который не испортит код при случайном нажатии.
                return f"Fix: # Manual fix required\nReason: {reason_part}"
            else:
                # Если модель выдала кашу без Reason
                return f"Fix: # Manual fix required\nReason: {content}"
        
        return content
    except Exception as e:
        return f"Fix: # Error\nReason: {str(e)}"