def safe_divide(a, b):
    try:
        result = a/b
    except ZeroDivisionError as e:
        return "Không chia được cho 0"
    return result

if __name__== "__main__":
    print(safe_divide(10,2))