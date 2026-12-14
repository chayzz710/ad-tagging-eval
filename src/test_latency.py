import os, time
from dotenv import load_dotenv
load_dotenv()
from google import genai

client = genai.Client()

t = time.time()
models = [m.name.replace("models/", "") for m in client.models.list()]
print("listing models took", round(time.time() - t, 1), "s")

skip = ("tts", "image", "live", "audio", "embedding", "native")
flash = [m for m in models if "flash" in m and not any(s in m for s in skip)]
print("candidates:", flash)

for m in flash[:6]:
    t = time.time()
    try:
        client.models.generate_content(model=m, contents="Say hi")
        print(f"{m}: {round(time.time() - t, 1)}s")
    except Exception as e:
        print(f"{m}: ERROR {str(e)[:80]}")