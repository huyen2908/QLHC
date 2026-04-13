import urllib.request
import time

time.sleep(2)  # Wait for app to start

try:
    with urllib.request.urlopen('http://localhost:5000/') as response:
        print('SUCCESS: Simple app is running!')
        print('Status:', response.status)
        content = response.read().decode('utf-8')
        print('Content:', content)
except Exception as e:
    print('ERROR:', str(e))
