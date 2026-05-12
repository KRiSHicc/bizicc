from ai_logic import LocalAI

# Оставляем инициализацию здесь
ai_engine = LocalAI()

def ask_ai(prompt):
    try:
        raw_content = ai_engine.get_completion(prompt)
        
        # 1. Убираем Markdown блоки
        content = raw_content.replace("```python", "").replace("```", "").strip()
        
        # 2. Если модель выдала "Fix:" несколько раз (бывает у мелких моделей),
        # берем только первую часть до Reason
        if content.count("Fix:") > 1:
            content = "Fix:" + content.split("Fix:")[1]
            
        # 3. Гарантируем, что Fix и Reason разделены
        if "Reason:" not in content:
            content += "\nReason: Security improvement based on Bandit report."
            
        return content
    except Exception as e:
        return f"Fix: # Check manually\nReason: AI Error: {str(e)}"