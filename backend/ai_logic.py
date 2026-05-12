import os
from llama_cpp import Llama

class LocalAI:
    def __init__(self):
        # Путь: backend/ -> корень -> models/
        base_dir = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
        model_path = os.path.join(base_dir, "models", "qwen2.5-coder-1.5b-instruct-q4_k_m.gguf")
        
        if not os.path.exists(model_path):
            raise FileNotFoundError(f"Модель не найдена: {model_path}")

        self.llm = Llama(
            model_path=model_path,
            n_ctx=2048,
            n_threads=os.cpu_count(),
            verbose=False
        )

    def get_completion(self, prompt):
        # Обертка ChatML для корректной работы Qwen
        formatted_prompt = f"<|im_start|>system\nYou are a security expert. Output strictly 'Fix:' and 'Reason:'.<|im_end|>\n<|im_start|>user\n{prompt}<|im_end|>\n<|im_start|>assistant\n"
        
        response = self.llm(
            formatted_prompt,
            max_tokens=512,
            temperature=0, # Для стабильности исправлений
            stop=["<|im_end|>", "<|im_start|>"],
            echo=False
        )
        return response["choices"][0]["text"].strip()