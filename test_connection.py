import httpx
import asyncio

async def test():
    try:
        async with httpx.AsyncClient() as client:
            resp = await client.get('http://rbi-server:5000/api/health', timeout=5)
            print(f'Success! Status: {resp.status_code}')
            print(f'Response: {resp.text}')
    except Exception as e:
        print(f'Failed! Error: {e}')

asyncio.run(test())
