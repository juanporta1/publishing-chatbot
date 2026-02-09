import os
from dotenv import load_dotenv
import requests
import time

load_dotenv()

IG_TOKEN = os.getenv("INSTAGRAM_ACCESS_TOKEN")
NGROK_URL = os.getenv("NGROK_URL")
USER_ID = 17841480092137006


# print(IG_TOKEN)
# print(NGROK_URL)
def wait_until_ready(creation_id):
    status_url = f"https://graph.facebook.com/v24.0/{creation_id}"
    params = {"fields": "status_code", "access_token": IG_TOKEN}

    while True:
        r = requests.get(status_url, params=params)
        status = r.json().get("status_code")
        print("Estado:", status)

        if status == "FINISHED":
            return
        if status == "ERROR":
            raise Exception("Error procesando el media")

        time.sleep(2)  # esperar 2 segundos


def publish():
    image_url = f"https://{NGROK_URL}/images/muerte-santiago-gallon-petro-uribe-pelean-redes-PP5033837.png"
    caption = "Brooo, que onda"

    # 1️⃣ Crear media
    r = requests.post(
        f"https://graph.facebook.com/v24.0/{USER_ID}/media",
        data={"image_url": image_url, "caption": caption, "access_token": IG_TOKEN},
    )
    print(r.json())
    creation_id = r.json()["id"]
    print("Creation ID:", creation_id)

    # 2️⃣ Esperar procesamiento
    wait_until_ready(creation_id)

    # 3️⃣ Publicar
    r = requests.post(
        f"https://graph.facebook.com/v24.0/{USER_ID}/media_publish",
        data={"creation_id": creation_id, "access_token": IG_TOKEN},
    )

    print("Publicado:", r.json())


publish()
