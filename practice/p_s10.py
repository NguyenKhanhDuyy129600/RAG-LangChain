def take_top(items, n=3):
    return items[:n]

items = [10,20,30]
result1 = take_top(items)
result2 = take_top(items, n=1)
print(result1)   
print(result2)   