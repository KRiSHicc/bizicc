# Общается с сетью
# 
# Пока не готов адекватный сервер с нейронками, буду тестить на локальном LMSю Там попробуем разные модели
# LMS работает на библиотеке openAI
from openai import OpenAI

# Указываем адрес локального сервера LM Studio
client = OpenAI(base_url="http://localhost:1234/v1", api_key="lm-studio")

def ask_ai(prompt):
    try:
        completion = client.chat.completions.create(
            model="qwen2.5-coder", 
            messages=[
                {
                    "role": "system", 
                    "content": "You are a specialized security patch generator. Your goal is to fix ONLY the specific line indicated. NEVER suggest changes for SQL if the issue is about shell commands, and vice versa. Output strictly 'Fix:' and 'Reason:'."
                },
                {"role": "user", "content": prompt}
            ],
            temperature=0.0, # Ставим в ноль для максимальной предсказуемости
        )
        content = completion.choices[0].message.content
        
        # Убираем возможные Markdown-теги, которые ИИ любит лепить
        return content.replace("```python", "").replace("```", "").strip()
    except Exception as e:
        return f"AI Error: {str(e)}"
