from fastapi import FastAPI
from typing import Dict, Any
from fastapi.staticfiles import StaticFiles
from fastapi.responses import HTMLResponse
import requests

app = FastAPI(title="GigaAgent")

class OllamaAgent:
    def __init__(self):
        self.base_url = "http://host.docker.internal:11434"
        self.model = "llama2:7b"
    
    def process_with_llm(self, prompt: str) -> str:
        try:
            payload = {
                "model": self.model,
                "prompt": prompt,
                "stream": False
            }
            response = requests.post(
                f"{self.base_url}/api/generate",
                json=payload,
                timeout=60
            )
            if response.status_code == 200:
                return response.json().get("response", "No response")
            else:
                return f"Error: {response.status_code}"
        except Exception as e:
            return f"Connection error: {str(e)}"

agent = OllamaAgent()

@app.get("/")
async def root():
    return {"message": "GigaAgent is running"}

@app.get("/health")
async def health():
    try:
        response = requests.get(f"{agent.base_url}/api/tags", timeout=10)
        if response.status_code == 200:
            return {
                "status": "healthy",
                "ollama": "connected",
                "model": agent.model
            }
        else:
            return {
                "status": "degraded",
                "ollama": f"error: {response.status_code}",
                "model": agent.model
            }
    except Exception as e:
        return {
            "status": "unhealthy",
            "ollama": f"disconnected: {str(e)}",
            "model": agent.model
        }

@app.post("/api/v1/task")
async def process_task(task: Dict[str, str]):
    task_text = task.get("task", "Test task")
    result = agent.process_with_llm(f"Task: {task_text}")
    return {
        "task": task_text,
        "result": result,
        "status": "completed"
    }

app.mount("/static", StaticFiles(directory="static"), name="static")

@app.get("/", response_class=HTMLResponse)
async def web_interface():
    return """
    <html>
    <head>
        <title>GigaAgent Web Interface</title>
        <style>
            body { font-family: Arial; max-width: 800px; margin: 0 auto; padding: 20px; }
            .chat { border: 1px solid #ccc; padding: 20px; height: 400px; overflow-y: scroll; margin-bottom: 20px; }
            .input { width: 100%; padding: 10px; margin-bottom: 10px; }
            .button { background: #007bff; color: white; padding: 10px 20px; border: none; cursor: pointer; }
        </style>
    </head>
    <body>
        <h1>🤖 GigaAgent Web Interface</h1>
        <div class="chat" id="chat"></div>
        <input class="input" type="text" id="message" placeholder="Введите задачу...">
        <button class="button" onclick="sendMessage()">Отправить</button>
        
        <script>
            async function sendMessage() {
                const message = document.getElementById('message').value;
                if (!message) return;
                
                addMessage('user', message);
                document.getElementById('message').value = '';
                
                const response = await fetch('/api/v1/task', {
                    method: 'POST',
                    headers: {'Content-Type': 'application/json'},
                    body: JSON.stringify({task: message})
                });
                
                const data = await response.json();
                addMessage('agent', data.result);
            }
            
            function addMessage(sender, text) {
                const chat = document.getElementById('chat');
                const msg = document.createElement('div');
                msg.innerHTML = `<strong>${sender}:</strong> ${text}`;
                msg.style.marginBottom = '10px';
                chat.appendChild(msg);
                chat.scrollTop = chat.scrollHeight;
            }
        </script>
    </body>
    </html>
    """