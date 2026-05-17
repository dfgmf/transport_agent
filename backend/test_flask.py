from dotenv import load_dotenv
load_dotenv()
from app_flask import app, optimizer, network

print('Testing optimizer.solve...')
result, success = optimizer.solve('A', 'E')
print('Success:', success)
print('Result:', result)