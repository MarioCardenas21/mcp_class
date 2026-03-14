from google import genai
from dotenv import load_dotenv
import os

load_dotenv()

client = genai.Client(api_key=os.getenv("GEMINI_API_KEY"))

interaction = client.interactions.create(
    model="gemini-2.5-flash",
    input="Di: interactions funcionando"
)

print(interaction.outputs[-1].text)