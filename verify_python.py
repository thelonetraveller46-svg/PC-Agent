
try:
    print(f"Result: {{'a': []}}.get('a', [None])[0]: {{'a': []}}.get('a', [None])[0]")
except Exception as e:
    print(f"Error 1: {e}")

try:
    print(f"Result: {{}}.get('a', [None])[0]: {{}}.get('a', [None])[0]")
except Exception as e:
    print(f"Error 2: {e}")
