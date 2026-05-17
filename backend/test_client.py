from dotenv import load_dotenv
load_dotenv()
from app_flask import app
import json

with app.test_client() as client:
    response = client.post(
        '/api/orders',
        data=json.dumps({
            'order_id': 'TEST_LLM',
            'start_node': 'A',
            'end_node': 'E',
            'start_lat': 31.2304,
            'start_lng': 121.4737,
            'end_lat': 31.2340,
            'end_lng': 121.4740,
            'weather': 'sunny',
            'time_of_day': 'day'
        }),
        content_type='application/json'
    )
    print('Status:', response.status_code)
    print('Data:', response.get_data(as_text=True)[:500])