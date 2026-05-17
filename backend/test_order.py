from dotenv import load_dotenv
load_dotenv()
from app_flask import app, create_order
import json

with app.test_request_context(
    '/api/orders',
    method='POST',
    content_type='application/json',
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
    })
):
    try:
        result = create_order()
        print('Result:', result)
    except Exception as e:
        print('Error:', str(e))
        import traceback
        traceback.print_exc()