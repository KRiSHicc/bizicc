// extension/src/extension.ts
import * as vscode from "vscode";
import axios from "axios";
import { spawn, ChildProcess } from "child_process";
import * as path from "path";
import * as net from "net";

let serverProcess: ChildProcess | null = null;5
let outputChannel: vscode.OutputChannel;

const diagnosticCollection = vscode.languages.createDiagnosticCollection("bizicc");

// Функция проверки, занят ли порт бэкенда
function checkPortOccupied(port: number, host: string = "127.0.0.1"): Promise<boolean> {
  return new Promise((resolve) => {
    const server = net.createServer();
    
    server.once("error", (err: any) => {
      if (err.code === "EADDRINUSE") {
        resolve(true); // Порт занят -> сервер работает
      } else {
        resolve(false);
      }
    });

    server.once("listening", () => {
      server.close();
      resolve(false); // Порт свободен -> сервер выключен
    });

    server.listen(port, host);
  });
}

// Функция гарантированного запуска сервера
async function ensureServerRunning(context: vscode.ExtensionContext): Promise<boolean> {
  const port = 8000;
  const isRunning = await checkPortOccupied(port);

  if (isRunning) {
    outputChannel.appendLine(`[BIZICC] Бэкенд уже запущен на порту ${port}.`);
    return true;
  }

  outputChannel.appendLine("[BIZICC] Бэкенд не отвечает. Пытаюсь запустить процесс...");
  
  const backendPath = path.join(context.extensionPath, "..", "backend");
  const pythonPath = path.join(context.extensionPath, "..", "venv", "bin", "python");

  try {
    serverProcess = spawn(pythonPath, ["-m", "uvicorn", "main:app", "--port", port.toString()], {
      cwd: backendPath,
    });

    serverProcess.stdout?.on("data", (data: any) => outputChannel.append(data.toString()));
    serverProcess.stderr?.on("data", (data: any) => outputChannel.append(data.toString()));
    
    serverProcess.on("close", (code: number | null) => {
      outputChannel.appendLine(`Сервер остановлен с кодом: ${code}`);
      serverProcess = null;
    });

    // Даем серверу 1.5-2 секунды на инициализацию, прежде чем пускать к нему запросы
    await new Promise((resolve) => setTimeout(resolve, 2000));
    
    // Финальная проверка, поднялся ли он
    const verifyRunning = await checkPortOccupied(port);
    if (verifyRunning) {
      outputChannel.appendLine("[BIZICC] Бэкенд успешно запущен и готов к работе.");
      return true;
    }
  } catch (err: any) {
    outputChannel.appendLine(`[BIZICC] Ошибка при запуске процесса: ${err.message}`);
  }

  return false;
}

export function activate(context: vscode.ExtensionContext) {
  outputChannel = vscode.window.createOutputChannel("BIZICC Backend");
  
  // Правильное формирование путей для кроссплатформенности
  const backendPath = path.join(context.extensionPath, "..", "backend");
  const pythonPath = path.join(context.extensionPath, "..", "venv", "bin", "python");

  outputChannel.appendLine("Запуск фонового сервера FastAPI...");

  // Используем spawn вместо exec для корректного убивания процесса без фантомных shell
  serverProcess = spawn(pythonPath, ["-m", "uvicorn", "main:app", "--port", "8000"], {
    cwd: backendPath,
  });

  serverProcess.stdout?.on("data", (data: any) => {
    outputChannel.append(data.toString());
  });

  serverProcess.stderr?.on("data", (data: any) => {
    outputChannel.append(data.toString());
  });

  serverProcess.on("close", (code: number | null) => {
    outputChannel.appendLine(`Сервер остановлен с кодом: ${code}`);
  });

  // Гарантированно убиваем сервер при деактивации расширения
  context.subscriptions.push({
    dispose: () => {
      if (serverProcess) {
        outputChannel.appendLine("Завершение процесса бэкенда...");
        serverProcess.kill("SIGTERM");
      }
    },
  });

  // Регистрация основной команды анализа
  let disposable = vscode.commands.registerCommand(
    "bizicc.analyzeFile",
    async () => {
      const editor = vscode.window.activeTextEditor;

      if (!editor) {
        vscode.window.showErrorMessage("Откройте файл для анализа!");
        return;
      }

      const supportedLanguages = ["python", "cpp", "go", "javascript", "typescript"];
      const currentLanguage = editor.document.languageId;

      if (!supportedLanguages.includes(currentLanguage)) {
        vscode.window.showErrorMessage(
          `Язык '${currentLanguage}' не поддерживается сканером BIZICC.`
        );
        return;
      }

      // Проверяем и поднимаем сервер перед анализом
      const serverReady = await ensureServerRunning(context);
      if (!serverReady) {
        vscode.window.showErrorMessage(
          "Не удалось запустить фоновый сервер BIZICC. Проверьте логи в Output панели 'BIZICC Backend'."
        );
        return;
      }

      const filePath = editor.document.fileName;
      const config = vscode.workspace.getConfiguration("bizicc");

      const aiMode = config.get<string>("aiMode", "local");
      const apiUrl = config.get<string>("apiUrl", "http://127.0.0.1:11434/v1");
      const apiKey = config.get<string>("apiKey", "");
      const language = config.get<string>("language", "Russian");
      
      let activeModelId = "";
      if (aiMode === "local") {
        activeModelId = config.get<string>("localModel", "qwen2.5-coder-1.5b-instruct-q4_k_m.gguf");
      } else if (aiMode === "ollama") {
        activeModelId = config.get<string>("ollamaModel", "qwen2.5-coder:1.5b");
      } else {
        activeModelId = config.get<string>("apiModel", "gemini-3.1-flash-lite");
      }

      vscode.window.setStatusBarMessage(`BIZICC: ${aiMode} | ${activeModelId}`, 4000);

      vscode.window.withProgress(
        {
          location: vscode.ProgressLocation.Notification,
          title: `BIZICC: Анализ [${currentLanguage.toUpperCase()}]...`,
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

            const issues = response.data.prompts;

            if (!issues || issues.length === 0) {
              vscode.window.showInformationMessage("✅ Код чист, уязвимостей не найдено!");
              return;
            }

            const outputChannelSec = vscode.window.createOutputChannel("BIZICC Security");
            outputChannelSec.clear();
            outputChannelSec.appendLine(`--- Найдено проблем: ${issues.length} --- \n`);

            const diagnostics: vscode.Diagnostic[] = [];
            
            issues.forEach((item: any) => {
              const range = new vscode.Range(
                new vscode.Position(item.line - 1, 0),
                new vscode.Position(item.line - 1, 100)
              );

              const diagnostic = new vscode.Diagnostic(
                range,
                `${item.issue}\n\n${item.explanation}`,
                vscode.DiagnosticSeverity.Warning
              );

              diagnostic.source = "BIZICC";
              diagnostics.push(diagnostic);
            });

            diagnosticCollection.set(editor.document.uri, diagnostics);

            context.subscriptions.push(
              vscode.languages.registerCodeActionsProvider(
                currentLanguage,
                new BiziccCodeActionProvider(),
                { providedCodeActionKinds: BiziccCodeActionProvider.providedCodeActionKinds }
              )
            );

            context.subscriptions.push(
              vscode.workspace.onDidChangeTextDocument((event) => {
                if (editor && event.document === editor.document) {
                  diagnosticCollection.delete(event.document.uri);
                }
              })
            );

            outputChannelSec.show();
            vscode.window.showWarningMessage(`BIZICC: Найдено ${issues.length} проблем. Детали в панели вывода.`);
            
          } catch (error) {
            vscode.window.showErrorMessage("Ошибка связи с бэкендом. Проверьте статус FastAPI.");
          }
        }
      );
    }
  );

  context.subscriptions.push(disposable);

  // Команда загрузки GGUF моделей с HuggingFace
  let downloadDisposable = vscode.commands.registerCommand(
    "bizicc.downloadModel",
    async () => {
      const repoId = await vscode.window.showInputBox({
        prompt: "HuggingFace Repo ID (Юзер/Репозиторий)",
        placeHolder: "unsloth/Qwen2.5-Coder-1.5B-Instruct-GGUF",
        value: "unsloth/Qwen2.5-Coder-1.5B-Instruct-GGUF",
      });

      if (!repoId) return;

      vscode.window.setStatusBarMessage("⏳ Проверка репозитория...", 3000);

      let availableQuants: string[] = [];
      try {
        const quantsRes = await axios.post("http://127.0.0.1:8000/get_quants", { repo_id: repoId });
        availableQuants = quantsRes.data.quants;
      } catch (err: any) {
        vscode.window.showErrorMessage(`Ошибка: Не удалось получить кванты. Убедитесь, что это GGUF репозиторий.`);
        return;
      }

      const quickPickItems = availableQuants.map((q) => ({
        label: q,
        description: `Формат ${q.toUpperCase()}`,
      }));

      const selectedQuant = await vscode.window.showQuickPick(quickPickItems, {
        placeHolder: `Выберите квант для скачивания:`,
      });

      if (!selectedQuant) return;

      try {
        const startRes = await axios.post("http://127.0.0.1:8000/download_model", {
          repo_id: repoId,
          quant_type: selectedQuant.label,
        });
        const taskId = startRes.data.task_id;

        vscode.window.withProgress(
          {
            location: vscode.ProgressLocation.Notification,
            title: `Загрузка модели [${selectedQuant.label.toUpperCase()}]`,
            cancellable: false,
          },
          async (progress) => {
            let isDone = false;
            while (!isDone) {
              await new Promise((resolve) => setTimeout(resolve, 1500));
              try {
                const statusRes = await axios.get(`http://127.0.0.1:8000/download_status/${taskId}`);
                const { status, message } = statusRes.data;

                progress.report({ message: message });

                if (status === "completed") {
                  isDone = true;
                  vscode.window.showInformationMessage(`🚀 Модель ${repoId} успешно загружена!`);
                } else if (status === "error") {
                  isDone = true;
                  vscode.window.showErrorMessage(`Ошибка загрузки: ${message}`);
                }
              } catch (statusErr) {
                isDone = true;
                vscode.window.showErrorMessage("Потеряна связь с бэкендом во время загрузки.");
              }
            }
          }
        );
      } catch (error) {
        vscode.window.showErrorMessage("Не удалось инициировать загрузку на бэкенде.");
      }
    }
  );

  context.subscriptions.push(downloadDisposable);
}

export function deactivate() {
  if (serverProcess) {
    serverProcess.kill("SIGTERM");
  }
}

// Провайдер Quick Fix для замены уязвимого кода
class BiziccCodeActionProvider implements vscode.CodeActionProvider {
  public static readonly providedCodeActionKinds = [vscode.CodeActionKind.QuickFix];

  provideCodeActions(
    document: vscode.TextDocument,
    range: vscode.Range | vscode.Selection,
    context: vscode.CodeActionContext
  ): vscode.CodeAction[] {
    return context.diagnostics
      .filter((diagnostic) => diagnostic.source === "BIZICC")
      .map((diagnostic) => this.createFix(document, diagnostic));
  }

  private createFix(document: vscode.TextDocument, diagnostic: vscode.Diagnostic): vscode.CodeAction {
    const fix = new vscode.CodeAction("BIZICC: Применить безопасный код", vscode.CodeActionKind.QuickFix);
    
    const explanation = diagnostic.message;
    // Парсим ответ ИИ: извлекаем все между "Fix:" и "Reason:"
    const fixMatch = explanation.match(/Fix:([\s\S]*?)Reason:/);
    const newCode = fixMatch ? fixMatch[1].trim() : null;

    if (newCode && !newCode.includes("Ручное исправление требуется") && !newCode.includes("Manual fix required")) {
      const edit = new vscode.WorkspaceEdit();
      edit.replace(document.uri, diagnostic.range, newCode);
      fix.edit = edit;
      fix.isPreferred = true;
    }

    fix.diagnostics = [diagnostic];
    return fix;
  }
}