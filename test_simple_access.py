import urllib.request

try:
    with urllib.request.urlopen('http://localhost:5000/') as response:
        print('Simple app is running - status:', response.status)
        content = response.read().decode('utf-8')
        print('Content:', content)
except Exception as e:
    print('Error:', e)
