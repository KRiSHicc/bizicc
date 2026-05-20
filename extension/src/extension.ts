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

      const config = vscode.workspace.getConfiguration("bizicc");

      // Строго указываем <string>, чтобы VS Code читал актуальный тип из package.json
      const aiMode = config.get<string>("aiMode", "local");
      const apiUrl = config.get<string>("apiUrl", "http://127.0.0.1:11434/v1");
      const apiKey = config.get<string>("apiKey", "");
      const aiModelId = config.get<string>("aiModelId", "gpt-4o-mini");

      // Показываем в статус-баре, что РЕАЛЬНО улетает на бэкенд при клике
      vscode.window.setStatusBarMessage(
        `BIZICC Отправка: ${aiMode} | ${aiModelId}`,
        4000,
      );

      // Показываем индикатор загрузки в статус-баре
      vscode.window.withProgress(
        {
          location: vscode.ProgressLocation.Notification,
          title: "BIZICC: Ищем уязвимости...",
          cancellable: false,
        },
        async () => {
          try {
            const response = await axios.post("http://127.0.0.1:8000/analyze", {
              file_path: filePath,
              ai_mode: aiMode,
              api_url: apiUrl,
              api_key: apiKey,
              ai_model_id: aiModelId,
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

            // Лампочки
            context.subscriptions.push(
              vscode.languages.registerCodeActionsProvider(
                "python",
                new BiziccCodeActionProvider(),
                {
                  providedCodeActionKinds:
                    BiziccCodeActionProvider.providedCodeActionKinds,
                },
              ),
            );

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

// Провайдер "быстрых фиксов" (лампочки)
class BiziccCodeActionProvider implements vscode.CodeActionProvider {
  public static readonly providedCodeActionKinds = [
    vscode.CodeActionKind.QuickFix,
  ];

  provideCodeActions(
    document: vscode.TextDocument,
    range: vscode.Range | vscode.Selection,
    context: vscode.CodeActionContext,
  ): vscode.CodeAction[] {
    // Для каждой найденной диагностики (желтой линии) создаем действие
    return context.diagnostics
      .filter((diagnostic) => diagnostic.source === "BIZICC")
      .map((diagnostic) => this.createFix(document, diagnostic));
  }

  private createFix(
    document: vscode.TextDocument,
    diagnostic: vscode.Diagnostic,
  ): vscode.CodeAction {
    const fix = new vscode.CodeAction(
      "Исправить с помощью BIZICC",
      vscode.CodeActionKind.QuickFix,
    );

    // Вытаскиваем код из объяснения (ищем блок после "Fix:")
    const explanation = diagnostic.message;
    const fixMatch = explanation.match(/Fix:([\s\S]*?)Reason:/);
    const newCode = fixMatch ? fixMatch[1].trim() : null;

    // Если модель прислала реальный код (а не заглушку ручного фикса), активируем лампочку
    if (newCode && !newCode.includes("# Manual fix required")) {
      const edit = new vscode.WorkspaceEdit();
      edit.replace(document.uri, diagnostic.range, newCode);
      fix.edit = edit;
    }

    fix.diagnostics = [diagnostic];
    fix.isPreferred = true; // Сделать основным вариантом
    return fix;
  }
}
