const { execFile } = require('child_process');

function safePingHost(userInput) {
    // Передаем команду и аргументы ОТДЕЛЬНО.
    // Теперь "; echo 'Хакнули!'" будет воспринято утилитой ping как кривой IP-адрес,
    // а не как новая команда для системы.
    execFile('ping', ['-c', '1', userInput], (error, stdout, stderr) => {
        if (error) {
            console.error(`Ошибка (безопасно обработана): ${error.message}`);
            return;
        }
        console.log(`Результат:\n${stdout}`);
    });
}

safePingHost("google.com; echo 'Хакнули!'");