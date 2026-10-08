import json 
payload = {"query": "QUERY" ,"answer": "ANSWER","vector":[0.2, 0.1]}
text = json.dumps(payload)
print(text)
print(type(text))
