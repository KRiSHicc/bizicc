from ai_logic import LocalAI

# Создаем объект один раз при импорте, чтобы не грузить модель на каждый чих
ai_engine = LocalAI()

def ask_ai(prompt):
    try:
        # Вызываем локальный инференс
        content = ai_engine.get_completion(prompt)
        
        # Очистка от мусора
        clean_content = content.replace("```python", "").replace("```", "").strip()
        return clean_content
    except Exception as e:
        return f"AI Error: {str(e)}"