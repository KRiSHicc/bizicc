import * as vscode from "vscode";
import axios from "axios";

const diagnosticCollection =
  vscode.languages.createDiagnosticCollection("bizicc");

export function activate(context: vscode.ExtensionContext) {
  // Регистрируем команду, которую прописали в package.json
  let disposable = vscode.commands.registerCommand(
    "bizicc.analyzeFile",
    async () => {
      const editor = vscode.window.activeTextEditor;

      // Проверяем, открыт ли файл и является ли он Python-файлом
      if (!editor || editor.document.languageId !== "python") {
        vscode.window.showErrorMessage("Откройте Python файл для анализа!");
        return;
      }

      const filePath = editor.document.fileName;

      // Показываем индикатор загрузки в статус-баре
      vscode.window.withProgress(
        {
          location: vscode.ProgressLocation.Notification,
          title: "BIZICC: Ищем уязвимости...",
          cancellable: false,
        },
        async () => {
          try {
            // Стучимся к FastAPI бэкенду
            const response = await axios.post("http://127.0.0.1:8000/analyze", {
              file_path: filePath,
            });

            const issues = response.data.prompts; // Тот самый список с Fix и Reason

            if (!issues || issues.length === 0) {
              vscode.window.showInformationMessage(
                "✅ Уязвимостей не найдено. Красава!",
              );
              return;
            }

            // Создаем панель вывода (Output Channel), чтобы не спамить в уведомления
            const outputChannel =
              vscode.window.createOutputChannel("BIZICC Security");
            outputChannel.clear();
            outputChannel.appendLine(
              `--- Найдено проблем: ${issues.length} --- \n`,
            );

            // Подчеркивания
            const diagnostics: vscode.Diagnostic[] = [];

            issues.forEach((item: any) => {
              // Создаем диапазон: от начала строки до конца (примерно 100 символов)
              const range = new vscode.Range(
                new vscode.Position(item.line - 1, 0),
                new vscode.Position(item.line - 1, 100),
              );

              const diagnostic = new vscode.Diagnostic(
                range,
                `${item.issue}\n\n${item.explanation}`,
                vscode.DiagnosticSeverity.Warning, // Желтое подчеркивание
              );

              diagnostic.source = "BIZICC";
              diagnostics.push(diagnostic);
            });

            // Применяем все подчеркивания к текущему файлу
            diagnosticCollection.set(editor.document.uri, diagnostics);

            outputChannel.show();
            vscode.window.showWarningMessage(
              `BIZICC: Найдено ${issues.length} проблем. Детали в выводе.`,
            );
          } catch (error) {
            vscode.window.showErrorMessage(
              "Ошибка: Бэкенд не отвечает. Проверь, запущен ли FastAPI.",
            );
          }
        },
      );
    },
  );

  context.subscriptions.push(disposable);
}

export function deactivate() {}
