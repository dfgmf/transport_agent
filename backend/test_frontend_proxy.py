import requests
import json

url = 'http://localhost:5173/api/orders'
data = {
    'order_id': 'TEST_FRONTEND',
    'start_node': 'A',
    'end_node': 'E',
    'start_lat': 31.2304,
    'start_lng': 121.4737,
    'end_lat': 31.2340,
    'end_lng': 121.4740,
    'weather': 'sunny',
    'time_of_day': 'day'
}

try:
    response = requests.post(url, data=json.dumps(data), headers={'Content-Type': 'application/json'})
    print('Status:', response.status_code)
    print('Response:', response.text[:500])
except Exception as e:
    print('Error:', str(e))