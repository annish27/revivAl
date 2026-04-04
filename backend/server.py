import cv2
import base64
import asyncio
from concurrent.futures import ThreadPoolExecutor
import numpy as np
from fastapi import FastAPI, WebSocket, WebSocketDisconnect
from fastapi.staticfiles import StaticFiles
from fastapi.responses import FileResponse
from warrior_analyzer import WarriorAnalyzer
from squat import SquatAnalyzer
from lunges_vision import LungeAnalyzer
from bark_tts import play_speech_directly

executor = ThreadPoolExecutor(max_workers=2)

app = FastAPI()
app.mount("/static", StaticFiles(directory="static"), name="static")

ANALYZER_MAP = {
    "warrior": WarriorAnalyzer,
    "squat":   SquatAnalyzer,
    "lunge":   LungeAnalyzer,
}

@app.get("/")
async def root():
    return FileResponse("static/index.html")

@app.websocket("/ws/{exercise}")
async def websocket_endpoint(websocket: WebSocket, exercise: str):
    await websocket.accept()

    AnalyzerClass = ANALYZER_MAP.get(exercise)
    if not AnalyzerClass:
        await websocket.close()
        return

    analyzer = AnalyzerClass()
    last_error = ""
    frame_count = 0

    try:
        while True:
            data = await websocket.receive_text()
            img_bytes = base64.b64decode(data.split(",")[1] if "," in data else data)
            np_arr = np.frombuffer(img_bytes, np.uint8)
            frame = cv2.imdecode(np_arr, cv2.IMREAD_COLOR)

            if frame is None:
                continue

            frame = cv2.resize(frame, (320, 240))

            # Run MediaPipe in thread so event loop doesn't block
            loop = asyncio.get_event_loop()
            result = await loop.run_in_executor(executor, lambda: analyzer.process_video(frame))

            _, buffer = cv2.imencode(".jpg", result["frame"], [cv2.IMWRITE_JPEG_QUALITY, 55])
            frame_b64 = base64.b64encode(buffer).decode("utf-8")

            tts_audio = None
            if result["error_text"] and result["error_text"] != last_error:
                last_error = result["error_text"]
                # TTS fire-and-forget, don't await it
                asyncio.ensure_future(play_speech_directly(result["error_text"], language="en"))

            frame_count += 1

            await websocket.send_json({
                "frame":     frame_b64,
                "rep_count": result["rep_count"],
                "angle":     result["angle"],
                "error":     result["error_text"],
                "tts":       tts_audio,
            })

    except WebSocketDisconnect:
        print(f"[{exercise}] client disconnected. {analyzer.generate_report()}")
