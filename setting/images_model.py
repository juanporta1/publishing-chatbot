import openai
import base64
import os
from dotenv import load_dotenv

load_dotenv()

api_key = os.getenv("OPENAI_KEY")
client = openai.OpenAI(api_key=api_key)


async def generate_image_func(prompt: str, name: str = "otter.png"):
    os.makedirs("images", exist_ok=True)  # <-- CLAVE

    result = client.images.generate(model="gpt-image-1", prompt=prompt)

    image_base64 = result.data[0].b64_json
    image_bytes = base64.b64decode(image_base64)

    with open(f"images/{name}.png", "wb") as f:
        f.write(image_bytes)
