import urllib.request
import time
import re

headers = {'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/124.0.0.0 Safari/537.36'}

url1 = 'https://www.basketball-reference.com/teams/ATL/2025/gamelog/'
req1 = urllib.request.Request(url1, headers=headers)
html1 = urllib.request.urlopen(req1).read().decode('utf-8')
print("Basic:", re.findall(r'<table[^>]*id="([^"]+)"', html1))

time.sleep(3.5)

url2 = 'https://www.basketball-reference.com/teams/ATL/2025/gamelog-advanced/'
req2 = urllib.request.Request(url2, headers=headers)
html2 = urllib.request.urlopen(req2).read().decode('utf-8')
print("Advanced:", re.findall(r'<table[^>]*id="([^"]+)"', html2))
