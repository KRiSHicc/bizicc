const { exec } = require('child_process');

function pingHost(userInput) {
    // Опасность: Если пользователь введет "google.com; cat /etc/passwd",
    // сервер сначала выполнит ping, а затем сольет пароли.
    const command = `ping -c 1 ${userInput}`; 
    
    exec(command, (error, stdout, stderr) => {
        if (error) {
            console.error(`Ошибка: ${error.message}`);
            return;
        }
        console.log(`Результат:\n${stdout}`);
    });
}

// Имитация атаки
pingHost("google.com; echo 'Хакнули!'");