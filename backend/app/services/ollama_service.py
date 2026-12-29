import os, base64
import httpx
URL = os.getenv('OLLAMA_URL', 'http://127.0.0.1:11434')
VISION = os.getenv('VISION_MODEL', 'gemma3:4b')
CHAT = os.getenv('CHAT_MODEL', 'gemma3:4b')
def chat(prompt, images=None, model=None):
    message = {'role':'user','content':prompt}
    if images: message['images'] = [base64.b64encode(x).decode() for x in images]
    with httpx.Client(timeout=180) as client:
        r = client.post(f'{URL}/api/chat', json={'model':model or (VISION if images else CHAT), 'messages':[message], 'stream':False})
        r.raise_for_status()
        return r.json()['message']['content']
def describe(image_bytes):
    return chat('Describe the visible diagram, chart, screenshot or image accurately. Include labels and relationships. Do not invent unreadable details.', [image_bytes])


async def chat_stream(prompt, model=None):
    import json
    import httpx

    payload = {
        'model': model or CHAT,
        'messages': [{'role': 'user', 'content': prompt}],
        'stream': True,
    }
    async with httpx.AsyncClient(timeout=180) as client:
        async with client.stream('POST', f'{URL}/api/chat', json=payload) as response:
            response.raise_for_status()
            async for line in response.aiter_lines():
                if not line:
                    continue
                data = json.loads(line)
                content = data.get('message', {}).get('content', '')
                if content:
                    yield content
