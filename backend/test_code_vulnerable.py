import os

# 1. Использование assert (Bandit B101)
assert 1 == 1 

# 2. Потенциальная SQL-инъекция (Bandit B608)
query = "SELECT * FROM users WHERE id = " + input()

# 3. Запуск системной команды через shell (Bandit B602)
os.system("echo hello")