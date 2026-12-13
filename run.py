import os

import uvicorn

if __name__ == "__main__":
    # 0.0.0.0 — сервер доступен по IP устройства из локальной сети
    host = os.getenv("HOST", "0.0.0.0")
    port = int(os.getenv("PORT", "8000"))
    uvicorn.run("app.main:app", host=host, port=port, reload=True)
