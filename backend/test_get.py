import requests

url = 'http://localhost:8000/api/riders'
try:
    response = requests.get(url)
    print('Status:', response.status_code)
    print('Response:', response.text[:500])
except Exception as e:
    print('Error:', str(e))