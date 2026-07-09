from app import app, head_to_head

with app.app_context():
    resp = head_to_head('BOS', 'NYK')
    if isinstance(resp, tuple):
        print(f"Status: {resp[1]}")
        print(resp[0].get_json())
    else:
        print(resp.get_json())
