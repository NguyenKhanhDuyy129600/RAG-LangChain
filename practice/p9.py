

def parse_option(api_key, **extra) -> dict:
    return {"api_key": api_key, **extra}

if __name__== "__main__":
    call = parse_option("key1231")
    print(call)    