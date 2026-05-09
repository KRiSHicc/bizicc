import * as vscode from 'vscode';
import axios from 'axios';

export function activate(context: vscode.ExtensionContext) {
    // Регистрируем команду, которую прописали в package.json
    let disposable = vscode.commands.registerCommand('bizicc.analyzeFile', async () => {
        const editor = vscode.window.activeTextEditor;
        
        // Проверяем, открыт ли файл и является ли он Python-файлом
        if (!editor || editor.document.languageId !== 'python') {
            vscode.window.showErrorMessage("Откройте Python файл для анализа!");
            return;
        }

        const filePath = editor.document.fileName;

        // Показываем индикатор загрузки в статус-баре
        vscode.window.withProgress({
            location: vscode.ProgressLocation.Notification,
            title: "BIZICC: Ищем уязвимости...",
            cancellable: false
        }, async () => {
            try {
                // Стучимся к FastAPI бэкенду
                const response = await axios.post('http://127.0.0.1:8000/analyze', {
                    file_path: filePath
                });

                const issues = response.data.prompts; // Тот самый список с Fix и Reason

                if (!issues || issues.length === 0) {
                    vscode.window.showInformationMessage("✅ Уязвимостей не найдено. Красава!");
                    return;
                }

                // Создаем панель вывода (Output Channel), чтобы не спамить в уведомления
                const outputChannel = vscode.window.createOutputChannel("BIZICC Security");
                outputChannel.clear();
                outputChannel.appendLine(`--- Найдено проблем: ${issues.length} --- \n`);

                issues.forEach((item: any, index: number) => {
                    outputChannel.appendLine(`[ПРОБЛЕМА #${index + 1}] Строка: ${item.line}`);
                    outputChannel.appendLine(`Суть: ${item.issue}`);
                    outputChannel.appendLine(`\n${item.explanation}`); // Тут Fix и Reason
                    outputChannel.appendLine("\n" + "-".repeat(50) + "\n");
                });

                outputChannel.show();
                vscode.window.showWarningMessage(`BIZICC: Найдено ${issues.length} проблем. Детали в выводе.`);

            } catch (error) {
                vscode.window.showErrorMessage("Ошибка: Бэкенд не отвечает. Проверь, запущен ли FastAPI.");
            }
        });
    });

    context.subscriptions.push(disposable);
}

export function deactivate() {}