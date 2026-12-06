import os
import zipfile
import tempfile
from fastapi import FastAPI, HTTPException
from fastapi.responses import HTMLResponse, FileResponse
from starlette.background import BackgroundTask

app = FastAPI(title="VS Code Play Market")

# Папка с вашими проектами VS Code (родительская папка для текущего проекта)
PROJECTS_DIR = os.path.abspath("..")
IGNORE_DIRS = {"venv", ".venv", "__pycache__", ".git", "node_modules", ".idea", ".vscode"}

def get_vscode_projects():
    projects = []
    if not os.path.exists(PROJECTS_DIR):
        return projects

    for item in sorted(os.listdir(PROJECTS_DIR)):
        item_path = os.path.join(PROJECTS_DIR, item)
        if os.path.isdir(item_path) and not item.startswith(".") and item not in IGNORE_DIRS:
            files_count = 0
            py_files = []
            for root, dirs, files in os.walk(item_path):
                dirs[:] = [d for d in dirs if d not in IGNORE_DIRS and not d.startswith(".")]
                for f in files:
                    if not f.startswith("."):
                        files_count += 1
                        if f.endswith(".py"):
                            py_files.append(f)
            
            projects.append({
                "name": item,
                "path": item_path,
                "files_count": files_count,
                "py_files": py_files[:4],
                "is_python": len(py_files) > 0
            })
    return projects

@app.get("/api/apps")
def list_apps():
    return get_vscode_projects()

@app.get("/install/{project_name}")
def install_project(project_name: str):
    # Защита от выхода за пределы директории
    if ".." in project_name or "/" in project_name:
        raise HTTPException(status_code=400, detail="Некорректное имя проекта")

    project_path = os.path.join(PROJECTS_DIR, project_name)
    if not os.path.isdir(project_path):
        raise HTTPException(status_code=404, detail="Проект не найден")

    # Создаем временный ZIP-архив проекта без venv и кэша
    tmp = tempfile.NamedTemporaryFile(delete=False, suffix=".zip")
    tmp.close()

    with zipfile.ZipFile(tmp.name, "w", zipfile.ZIP_DEFLATED) as zipf:
        for root, dirs, files in os.walk(project_path):
            dirs[:] = [d for d in dirs if d not in IGNORE_DIRS and not d.startswith(".")]
            for file in files:
                if not file.startswith("."):
                    full_path = os.path.join(root, file)
                    rel_path = os.path.relpath(full_path, PROJECTS_DIR)
                    zipf.write(full_path, rel_path)

    return FileResponse(
        path=tmp.name,
        filename=f"{project_name}.zip",
        media_type="application/zip",
        background=BackgroundTask(os.remove, tmp.name)
    )

@app.get("/", response_class=HTMLResponse)
def index():
    return """
    <!DOCTYPE html>
    <html lang="ru">
    <head>
        <meta charset="UTF-8">
        <title>VS Code Play Market</title>
        <style>
            body { font-family: 'Segoe UI', Roboto, sans-serif; background: #f8f9fa; color: #202124; margin: 0; padding: 0; }
            header { background: #ffffff; padding: 16px 32px; box-shadow: 0 1px 3px rgba(0,0,0,0.1); display: flex; align-items: center; gap: 12px; }
            header h1 { margin: 0; font-size: 22px; color: #01875f; }
            .container { max-width: 1000px; margin: 30px auto; padding: 0 20px; }
            .subtitle { color: #5f6368; margin-bottom: 24px; font-size: 14px; }
            .grid { display: grid; grid-template-columns: repeat(auto-fill, minmax(280px, 1fr)); gap: 20px; }
            .card { background: white; border-radius: 12px; padding: 20px; box-shadow: 0 1px 3px rgba(0,0,0,0.12); display: flex; flex-direction: column; justify-content: space-between; transition: transform 0.15s; }
            .card:hover { transform: translateY(-2px); box-shadow: 0 4px 12px rgba(0,0,0,0.15); }
            .app-header { display: flex; align-items: center; gap: 15px; margin-bottom: 12px; }
            .icon { width: 56px; height: 56px; border-radius: 14px; background: linear-gradient(135deg, #01875f, #00b0ff); color: white; display: flex; align-items: center; justify-content: center; font-size: 24px; font-weight: bold; flex-shrink: 0; }
            .title { font-size: 18px; font-weight: 600; margin: 0; word-break: break-word; }
            .meta { font-size: 13px; color: #5f6368; margin-top: 4px; }
            .files { font-size: 12px; color: #70757a; background: #f1f3f4; padding: 8px; border-radius: 6px; margin-bottom: 16px; }
            .btn { display: block; text-align: center; background: #01875f; color: white; text-decoration: none; padding: 10px; border-radius: 8px; font-weight: 500; transition: background 0.2s; }
            .btn:hover { background: #016e4d; }
        </style>
    </head>
    <body>
        <header>
            <span style="font-size: 28px;">▶️</span>
            <h1>VS Code Play Market</h1>
        </header>
        <div class="container">
            <div class="subtitle" id="dirInfo">Загрузка списка проектов...</div>
            <div class="grid" id="appGrid"></div>
        </div>
        <script>
            async function loadApps() {
                const res = await fetch('/api/apps');
                const apps = await res.json();
                document.getElementById('dirInfo').innerText = `Найдено проектов в вашей рабочей папке: ${apps.length}`;
                
                const grid = document.getElementById('appGrid');
                if (apps.length === 0) {
                    grid.innerHTML = '<p>Проекты не найдены. Проверьте путь PROJECTS_DIR в main.py.</p>';
                    return;
                }
                grid.innerHTML = apps.map(app => `
                    <div class="card">
                        <div>
                            <div class="app-header">
                                <div class="icon">${app.name[0].toUpperCase()}</div>
                                <div>
                                    <h3 class="title">${app.name}</h3>
                                    <div class="meta">${app.is_python ? '🐍 Python проект' : '📁 Папка проекта'} • Файлов: ${app.files_count}</div>
                                </div>
                            </div>
                            <div class="files">
                                ${app.py_files.length ? 'Скрипты: ' + app.py_files.join(', ') : 'Содержит файлы проекта'}
                            </div>
                        </div>
                        <a href="/install/${encodeURIComponent(app.name)}" class="btn">Установить (.zip)</a>
                    </div>
                `).join('');
            }
            loadApps();
        </script>
    </body>
    </html>
    """
