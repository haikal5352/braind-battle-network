import socket
import json
import time
import threading

SERVER_IP = '127.0.0.1'
SERVER_PORT = 5000

def test_client(name):
    client = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
    try:
        client.connect((SERVER_IP, SERVER_PORT))
        print(f"[{name}] Connected")
        
        # 1. Login
        msg = json.dumps({"type": "LOGIN", "name": name})
        client.send(msg.encode('utf-8'))
        
        # 2. Wait for Question
        while True:
            data = client.recv(4096).decode('utf-8')
            if not data: break
            
            try:
                # Handle potentially sticky packets by picking the first valid JSON
                # This is a simple test, assuming server sends clean packets mostly
                if "}{" in data:
                    print(f"[{name}] sticky packet detected, taking first part")
                    data = data.split("}{")[0] + "}"
                    
                msg = json.loads(data)
                print(f"[{name}] Recv: {msg.get('type')}")
                
                if msg.get("type") == "QUESTION":
                    q_id = msg['payload']['id']
                    # Answer immediately
                    ans = {"type": "ANSWER", "payload": {"question_id": q_id, "answer_index": 1}}
                    client.send(json.dumps(ans).encode('utf-8'))
                    print(f"[{name}] Sent Answer for Q{q_id}")
                    
                if msg.get("type") == "GAME_OVER":
                    print(f"[{name}] Game Over Received")
                    break
                    
            except json.JSONDecodeError:
                print(f"[{name}] JSON Error: {data}")
                
    except Exception as e:
        print(f"[{name}] Error: {e}")
    finally:
        client.close()

if __name__ == "__main__":
    t1 = threading.Thread(target=test_client, args=("Tester1",))
    t2 = threading.Thread(target=test_client, args=("Tester2",))
    
    t1.start()
    t2.start()
    
    t1.join()
    t2.join()
