import cv2
import asyncio
from warrior_analyzer import WarriorAnalyzer
from squat import SquatAnalyzer
from lunges_vision import LungeAnalyzer
from bark_tts import play_speech_directly

ANALYZERS = {
    '1': ('Warrior Pose', WarriorAnalyzer),
    '2': ('Squats',       SquatAnalyzer),
    '3': ('Lunges',       LungeAnalyzer),
}

async def run_exercise(name, analyzer):
    cap = cv2.VideoCapture(0)
    print(f"\n--- {name} started. Press 'q' to quit, 'r' to reset ---")

    last_error = ""
    frame_count = 0

    while cap.isOpened():
        ret, frame = cap.read()
        if not ret:
            break

        result = analyzer.process_video(frame)

        cv2.putText(result["frame"], f"Reps/Hold: {result['rep_count']}",
                    (10, 30), cv2.FONT_HERSHEY_SIMPLEX, 1, (0, 255, 0), 2)
        cv2.putText(result["frame"], f"Angle: {result['angle']}",
                    (10, 70), cv2.FONT_HERSHEY_SIMPLEX, 1, (255, 255, 0), 2)
        cv2.putText(result["frame"], f"Exercise: {name}",
                    (10, 110), cv2.FONT_HERSHEY_SIMPLEX, 0.7, (200, 200, 200), 2)

        if result["error_text"]:
            cv2.putText(result["frame"], result["error_text"],
                        (10, 150), cv2.FONT_HERSHEY_SIMPLEX, 0.8, (0, 0, 255), 2)
            if result["error_text"] != last_error or frame_count % 90 == 0:
                last_error = result["error_text"]
                asyncio.ensure_future(play_speech_directly(result["error_text"], language="en"))

        frame_count += 1
        cv2.imshow(f'AI Fitness Trainer - {name}', result["frame"])

        key = cv2.waitKey(1) & 0xFF
        if key == ord('q'):
            print(analyzer.generate_report())
            break
        elif key == ord('r'):
            analyzer.reset_counters()

    cap.release()
    cv2.destroyAllWindows()

async def main():
    print("=== AI Fitness Trainer ===")
    print("1 → Warrior Pose")
    print("2 → Squats")
    print("3 → Lunges")
    print("q → Quit")

    while True:
        choice = input("\nChoose exercise: ").strip()
        if choice == 'q':
            break
        elif choice in ANALYZERS:
            name, AnalyzerClass = ANALYZERS[choice]
            analyzer = AnalyzerClass()
            await run_exercise(name, analyzer)
        else:
            print("Invalid choice.")

if __name__ == "__main__":
    asyncio.run(main())
