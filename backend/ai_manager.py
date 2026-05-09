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
            model="qwen2.5-coder-1.5b-instruct",
            messages=[
                {"role": "system", "content": "You are a Senior Security Engineer. Respond only in the requested format."},
                {"role": "user", "content": prompt}
            ],
            temperature=0.3, # Понижаем температуру для более точных ответов
        )
        return completion.choices[0].message.content
    except Exception as e:
        return f"AI Error: {str(e)}"
