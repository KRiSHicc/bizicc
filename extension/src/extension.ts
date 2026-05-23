import * as vscode from "vscode";
import axios from "axios";
import { exec, ChildProcess } from "child_process";

let serverProcess: ChildProcess | null = null;
let outputChannel: vscode.OutputChannel;

const diagnosticCollection =
  vscode.languages.createDiagnosticCollection("bizicc");

export function activate(context: vscode.ExtensionContext) {
  // Создаем канал в панели "Выходные данные" для логов бэкенда
  outputChannel = vscode.window.createOutputChannel("BIZICC Backend");

  // Определяем путь к бэкенду и виртуальному окружению (поднимись из extension в корень и зайди в backend)
  const extensionPath = context.extensionPath;
  // Скрипт запуска для Linux (используем venv из корня проекта)
  const startCommand = `../venv/bin/python -m uvicorn main:app --port 8000`;

  outputChannel.appendLine("Запуск фонового сервера FastAPI...");

  // Запускаем процесс, указав рабочую директорию (cwd) как папку backend
  serverProcess = exec(startCommand, {
    cwd: `${extensionPath}/../backend`,
  });

  serverProcess.on("error", (err) => {
    vscode.window.showErrorMessage(`Ошибка запуска процесса: ${err.message}`);
  });

  // Перенаправляем логи uvicorn в нашу панель Output
  serverProcess.stdout?.on("data", (data: string | any) => {
    outputChannel.append(data.toString());
  });

  serverProcess.stderr?.on("data", (data: string | any) => {
    outputChannel.append(data.toString());
  });

  serverProcess.on("close", (code: number | null) => {
    outputChannel.appendLine(`Сервер остановился с кодом: ${code}`);
  });

  // Убиваем сервер, когда VS Code закрывается
  context.subscriptions.push({
    dispose: () => {
      if (serverProcess) {
        outputChannel.appendLine("Уничтожение процесса сервера...");
        serverProcess.kill();
      }
    },
  });

  // Регистрируем команду, которую прописали в package.json
  let disposable = vscode.commands.registerCommand(
    "bizicc.analyzeFile",
    async () => {
      const editor = vscode.window.activeTextEditor;

      if (!editor) {
        vscode.window.showErrorMessage("Откройте файл для анализа!");
        return;
      }

      // Проверяем, входит ли язык открытого файла в список поддерживаемых
      const supportedLanguages = [
        "python",
        "cpp",
        "go",
        "javascript",
        "typescript",
      ];
      const currentLanguage = editor.document.languageId;

      if (!supportedLanguages.includes(currentLanguage)) {
        vscode.window.showErrorMessage(
          `Язык '${currentLanguage}' не поддерживается сканером BIZICC. Откройте Python, C++, Go или JS/TS файл!`,
        );
        return;
      }

      const filePath = editor.document.fileName;
      const config = vscode.workspace.getConfiguration("bizicc");

      const aiMode = config.get<string>("aiMode", "local");
      const apiUrl = config.get<string>("apiUrl", "http://127.0.0.1:11434/v1");
      const apiKey = config.get<string>("apiKey", "");
      const language = config.get<string>("language", "Russian");

      // Динамически определяем, какой ID модели отправить на бэкенд
      let activeModelId = "";
      if (aiMode === "local") {
        activeModelId = config.get<string>(
          "localModel",
          "qwen2.5-coder-1.5b-instruct-q4_k_m.gguf",
        );
      } else if (aiMode === "ollama") {
        activeModelId = config.get<string>("ollamaModel", "qwen2.5-coder:1.5b");
      } else {
        activeModelId = config.get<string>("apiModel", "gemini-3.1-flash-lite");
      }

      // Показываем в статус-баре актуальную информацию
      vscode.window.setStatusBarMessage(
        `BIZICC Отправка: ${aiMode} | ${activeModelId}`,
        4000,
      );

      // Показываем индикатор загрузки в статус-баре
      vscode.window.withProgress(
        {
          location: vscode.ProgressLocation.Notification,
          title: `BIZICC: Ищем уязвимости [${currentLanguage.toUpperCase()}]...`,
          cancellable: false,
        },
        async () => {
          try {
            const response = await axios.post("http://127.0.0.1:8000/analyze", {
              file_path: filePath,
              ai_mode: aiMode,
              api_url: apiUrl,
              api_key: apiKey,
              ai_model_id: activeModelId,
              language: language,
            });

            const issues = response.data.prompts; // Список с Fix и Reason от бэкенда

            if (!issues || issues.length === 0) {
              vscode.window.showInformationMessage(
                "✅ Уязвимостей не найдено. Красава!",
              );
              return;
            }

            // Создаем панель вывода
            const outputChannelSec =
              vscode.window.createOutputChannel("BIZICC Security");
            outputChannelSec.clear();
            outputChannelSec.appendLine(
              `--- Найдено проблем: ${issues.length} --- \n`,
            );

            // Формируем подчеркивания
            const diagnostics: vscode.Diagnostic[] = [];

            issues.forEach((item: any) => {
              const range = new vscode.Range(
                new vscode.Position(item.line - 1, 0),
                new vscode.Position(item.line - 1, 100),
              );

              const diagnostic = new vscode.Diagnostic(
                range,
                `${item.issue}\n\n${item.explanation}`,
                vscode.DiagnosticSeverity.Warning,
              );

              diagnostic.source = "BIZICC";
              diagnostics.push(diagnostic);
            });

            // Применяем маркеры к текущему файлу
            diagnosticCollection.set(editor.document.uri, diagnostics);

            // АКТИВАЦИЯ ЛАМПОЧЕК: Регистрируем провайдер быстрых фиксов специально под текущий язык файла
            context.subscriptions.push(
              vscode.languages.registerCodeActionsProvider(
                currentLanguage,
                new BiziccCodeActionProvider(),
                {
                  providedCodeActionKinds:
                    BiziccCodeActionProvider.providedCodeActionKinds,
                },
              ),
            );

            context.subscriptions.push(
              vscode.workspace.onDidChangeTextDocument(
                (event: vscode.TextDocumentChangeEvent) => {
                  const activeEditor = vscode.window.activeTextEditor;
                  if (
                    activeEditor &&
                    event.document === activeEditor.document
                  ) {
                    diagnosticCollection.delete(event.document.uri);
                  }
                },
              ),
            );

            outputChannelSec.show();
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

  // Команда для скачивания модели с HuggingFace
  let downloadDisposable = vscode.commands.registerCommand(
    "bizicc.downloadModel",
    async () => {
      // 1. Запрашиваем репозиторий
      const repoId = await vscode.window.showInputBox({
        prompt: "Введите HuggingFace Repo ID (Формат: Юзер/Репозиторий)",
        placeHolder: "Например: unsloth/Qwen2.5-Coder-1.5B-Instruct-GGUF",
        value: "unsloth/Qwen2.5-Coder-1.5B-Instruct-GGUF",
      });

      if (!repoId) return;

      // Показываем уведомление, что мы проверяем репозиторий
      vscode.window.setStatusBarMessage(
        "⏳ Проверяю репозиторий на HuggingFace...",
        3000,
      );

      let availableQuants: string[] = [];
      try {
        const quantsRes = await axios.post("http://127.0.0.1:8000/get_quants", {
          repo_id: repoId,
        });
        availableQuants = quantsRes.data.quants;
      } catch (err: any) {
        vscode.window.showErrorMessage(
          `Ошибка: Не удалось найти кванты в '${repoId}'. Убедись, что это GGUF репозиторий.`,
        );
        return;
      }

      // 2. Формируем список для QuickPick на основе ответа бэкенда
      const quickPickItems = availableQuants.map((q) => ({
        label: q,
        description: `Скачать файл конфигурации ${q.toUpperCase()}`,
      }));

      const selectedQuant = await vscode.window.showQuickPick(quickPickItems, {
        placeHolder: `Найдено квантов: ${availableQuants.length}. Выберите подходящий:`,
      });

      if (!selectedQuant) return;
      const quantType = selectedQuant.label;

      // 3. Отправляем запрос на загрузку
      try {
        const startRes = await axios.post(
          "http://127.0.0.1:8000/download_model",
          {
            repo_id: repoId,
            quant_type: quantType,
          },
        );

        const taskId = startRes.data.task_id;

        // 4. Запускаем красивый прогресс-бар в VS Code
        vscode.window.withProgress(
          {
            location: vscode.ProgressLocation.Notification,
            title: `BIZICC: Загрузка модели [${quantType.toUpperCase()}]`,
            cancellable: false,
          },
          async (progress) => {
            let isDone = false;
            while (!isDone) {
              // Спим 1.5 секунды между опросами статуса
              await new Promise((resolve) =>
                (globalThis as any).setTimeout(resolve, 1500),
              );

              try {
                const statusRes = await axios.get(
                  `http://127.0.0.1:8000/download_status/${taskId}`,
                );
                const { status, message } = statusRes.data;

                // Обновляем текст внутри уведомления VS Code
                progress.report({ message: message });

                if (status === "completed") {
                  isDone = true;
                  vscode.window.showInformationMessage(
                    `🚀 Модель ${repoId} (${quantType}) успешно загружена локально!`,
                  );
                } else if (status === "error") {
                  isDone = true;
                  vscode.window.showErrorMessage(`Ошибка загрузки: ${message}`);
                }
              } catch (statusErr) {
                isDone = true;
                vscode.window.showErrorMessage(
                  "Потеряна связь с бэкендом при загрузке модели.",
                );
              }
            }
          },
        );
      } catch (error) {
        vscode.window.showErrorMessage(
          "Не удалось запустить процесс загрузки на бэкенде.",
        );
      }
    },
  );

  context.subscriptions.push(downloadDisposable);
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
