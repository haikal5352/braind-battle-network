import socket
import threading
import json
import time

# --- CONFIGURATION ---
SERVER_IP = '127.0.0.1'
SERVER_PORT = 5000
MAX_CLIENTS = 10

# --- GAME DATA ---
QUESTIONS = [
    {
        "id": 1,
        "text": "What does TCP stand for?",
        "options": ["Transfer Control Protocol", "Transmission Control Protocol", "Transmitter Control Protocol", "Total Control Protocol"],
        "answer": 1, # Index of the correct option (0-3)
        "duration": 15
    },
    {
        "id": 2,
        "text": "Which layer is IP found in?",
        "options": ["Application", "Transport", "Network", "Link"],
        "answer": 2,
        "duration": 15
    },
    {
        "id": 3,
        "text": "What is the port number for HTTP?",
        "options": ["21", "53", "80", "443"],
        "answer": 2,
        "duration": 15
    },
     {
        "id": 4,
        "text": "Which of these is NOT a private IP address?",
        "options": ["192.168.1.1", "10.0.0.5", "172.16.0.1", "8.8.8.8"],
        "answer": 3,
        "duration": 15
    },
    {
        "id": 5,
        "text": "Which protocol is connectionless?",
        "options": ["TCP", "UDP", "FTP", "SMTP"],
        "answer": 1,
        "duration": 15
    },
    {
        "id": 6,
        "text": "What does DNS stand for?",
        "options": ["Domain Name System", "Data Network Service", "Digital Name Server", "Domain Network Socket"],
        "answer": 0,
        "duration": 15
    },
    {
        "id": 7,
        "text": "Which command is used to check connectivity?",
        "options": ["ipconfig", "netstat", "ping", "ssh"],
        "answer": 2,
        "duration": 15
    },
    {
        "id": 8,
        "text": "What is the HTTP status code for 'Not Found'?",
        "options": ["200", "500", "403", "404"],
        "answer": 3,
        "duration": 15
    },
    {
        "id": 9,
        "text": "Which layer manages Frames?",
        "options": ["Physical", "Data Link", "Network", "Transport"],
        "answer": 1,
        "duration": 15
    },
    {
        "id": 10,
        "text": "What is the standard port for SSH?",
        "options": ["21", "22", "23", "25"],
        "answer": 1,
        "duration": 15
    }
]

# --- GLOBAL STATE ---
clients = [] # List of ClientThread objects
game_started = False
lock = threading.Lock()
scores = {} # username -> score
player_answers = {} # question_id -> {username: answer_index}

class ClientThread(threading.Thread):
    def __init__(self, client_socket, address):
        threading.Thread.__init__(self)
        self.client_socket = client_socket
        self.address = address
        self.username = None
        self.connected = True

    def run(self):
        print(f"[NEW CONNECTION] {self.address} connected.")
        try:
            while self.connected:
                message = self.client_socket.recv(1024).decode('utf-8')
                if not message:
                    break
                
                # Handle potential sticky packets (multiple JSONs in one recv)
                # For simplicity in this project, we assume one JSON per send or handle exceptions if malformed
                # A robust way is to use a delimiter, but here we try-catch JSONDecode.
                try:
                    data = json.loads(message)
                    self.handle_message(data)
                except json.JSONDecodeError:
                    print(f"Received malformed JSON from {self.address}: {message}")
                    
        except ConnectionResetError:
            pass
        except Exception as e:
            print(f"[ERROR] Client {self.address} error: {e}")
        finally:
            self.disconnect()

    def handle_message(self, data):
        msg_type = data.get("type")
        
        if msg_type == "LOGIN":
            self.username = data.get("name")
            with lock:
                scores[self.username] = 0
            print(f"[LOGIN] {self.username} joined from {self.address}")
            # Potentially send a "WAITING_ROOM" status or just acknowledge
            
        elif msg_type == "ANSWER":
            if not self.username:
                return # Ignore if not logged in
                
            payload = data.get("payload")
            q_id = payload.get("question_id")
            ans_index = payload.get("answer_index")
            
            with lock:
                if q_id not in player_answers:
                    player_answers[q_id] = {}
                player_answers[q_id][self.username] = ans_index
            
            print(f"[ANSWER] {self.username} answered {ans_index} for Q{q_id}")

    def send_json(self, data):
        try:
            msg = json.dumps(data)
            self.client_socket.send(msg.encode('utf-8'))
        except Exception as e:
            print(f"[SEND ERROR] to {self.username}: {e}")
            self.connected = False

    def disconnect(self):
        self.connected = False
        with lock:
            if self in clients:
                clients.remove(self)
                print(f"[DISCONNECT] {self.username} ({self.address}) disconnected.")
            self.client_socket.close()

def broadcast(data):
    with lock:
        for client in clients:
            client.send_json(data)

def game_loop():
    global game_started
    print("[GAME] Waiting for players...")
    while len(clients) < 1: # Wait for at least 1 player
        time.sleep(1)
    
    print("[GAME] Starting in 5 seconds...")
    time.sleep(5)
    game_started = True
    
    for q in QUESTIONS:
        q_id = q["id"]
        q_duration = q["duration"]
        
        # 1. Send Question
        print(f"[GAME] Sending Question {q_id}")
        broadcast({
            "type": "QUESTION",
            "payload": {
                "id": q_id,
                "text": q["text"],
                "options": q["options"],
                "duration": q_duration
            }
        })
        
        # 2. Wait for duration
        time.sleep(q_duration)
        
        # 3. Process Answers & Update Scores
        print(f"[GAME] logic for Q{q_id}")
        with lock:
            current_answers = player_answers.get(q_id, {})
            correct_ans = q["answer"]
            
            for client in clients:
                user = client.username
                if user and user in current_answers:
                    if current_answers[user] == correct_ans:
                        scores[user] = scores.get(user, 0) + 10
            
            # Prepare Leaderboard Data
            sorted_scores = sorted(scores.items(), key=lambda x: x[1], reverse=True)
            lb_payload = [{"name": k, "score": v} for k, v in sorted_scores]
        
        # 4. Send Leaderboard
        broadcast({
            "type": "LEADERBOARD",
            "payload": lb_payload
        })
        
        # Small pause before next question
        time.sleep(3)

    # End Game
    print("[GAME] Quiz Finished")
    broadcast({
        "type": "GAME_OVER",
        "payload": {"message": "Quiz Finished! Thanks for playing."}
    })

def start_server():
    server = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
    server.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
    server.bind((SERVER_IP, SERVER_PORT))
    server.listen(MAX_CLIENTS)
    print(f"[START] Server listening on {SERVER_IP}:{SERVER_PORT}")
    
    # Start Game Loop in a separate thread so it doesn't block accepting clients
    game_thread = threading.Thread(target=game_loop)
    game_thread.daemon = True
    game_thread.start()

    while True:
        client_sock, addr = server.accept()
        new_client = ClientThread(client_sock, addr)
        with lock:
            clients.append(new_client)
        new_client.start()

if __name__ == "__main__":
    start_server()
