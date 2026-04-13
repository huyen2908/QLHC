import urllib.request

try:
    with urllib.request.urlopen('http://localhost:5000/') as response:
        print('App is running - status:', response.status)
        content = response.read().decode('utf-8')[:200]
        print('Content preview:', content)
except Exception as e:
    print('Error:', e)
