import tkinter as tk
from tkinter import messagebox, font
import socket
import threading
import json

SERVER_IP = '127.0.0.1'
SERVER_PORT = 5000

# --- THEME CONFIGURAITON ---
COLOR_BG = "#1a1a2e"       # Dark Navy
COLOR_ACCENT = "#e94560"   # Neon Red/Pink
COLOR_SEC = "#0f3460"      # Dark Blue
COLOR_TEXT = "#eaeaea"     # Off-white
COLOR_BTN = "#16213e"      # Button Dark
COLOR_BTN_HOVER = "#e94560" 

class QuizGameGUI:
    def __init__(self, root):
        self.root = root
        self.root.title("BrainBattle Network - BATTLE MODE")
        self.root.geometry("800x600")
        self.root.configure(bg=COLOR_BG)
        
        self.client_socket = None
        self.is_connected = False
        self.username = ""
        self.current_question_id = None
        
        # Custom Fonts
        self.font_header = font.Font(family="Helvetica", size=20, weight="bold")
        self.font_main = font.Font(family="Helvetica", size=14)
        self.font_timer = font.Font(family="Courier", size=24, weight="bold")
        
        # --- LOGIN LAYER ---
        self.frame_login = tk.Frame(self.root, bg=COLOR_BG)
        
        tk.Label(self.frame_login, text="⚔️ BRAIN BATTLE ⚔️", font=("Verdana", 30, "bold"), bg=COLOR_BG, fg=COLOR_ACCENT).pack(pady=50)
        
        tk.Label(self.frame_login, text=" USERNAME:", font=self.font_main, bg=COLOR_BG, fg=COLOR_TEXT).pack()
        self.entry_name = tk.Entry(self.frame_login, font=self.font_main, bg=COLOR_SEC, fg=COLOR_TEXT, insertbackground='white')
        self.entry_name.pack(pady=10, ipady=5, ipadx=5)
        
        self.btn_connect = tk.Button(self.frame_login, text="ENTER QUIZ ARENA", font=self.font_header, 
                                     bg=COLOR_ACCENT, fg="white", activebackground="white", activeforeground=COLOR_ACCENT,
                                     command=self.connect_to_server, relief="flat", padx=20, pady=10)
        self.btn_connect.pack(pady=30)
        
        self.frame_login.pack(fill="both", expand=True)

        # --- BATTLE AREA (QUIZ) ---
        self.frame_quiz = tk.Frame(self.root, bg=COLOR_BG)
        # Grid Layout: 
        # Row 0: Top Bar (Timer, Status)
        # Row 1: Split (Left: Question, Right: Leaderboard)
        
        # > Top Bar
        self.frame_top = tk.Frame(self.frame_quiz, bg=COLOR_SEC, height=80)
        self.frame_top.pack(side="top", fill="x")
        
        self.lbl_timer = tk.Label(self.frame_top, text="WAITING...", font=self.font_timer, bg=COLOR_SEC, fg=COLOR_ACCENT)
        self.lbl_timer.pack(side="left", padx=20, pady=20)
        
        self.lbl_status = tk.Label(self.frame_top, text="PREPARE FOR BATTLE", font=("Helvetica", 12, "italic"), bg=COLOR_SEC, fg="white")
        self.lbl_status.pack(side="right", padx=20)

        # > Content Area
        self.frame_content = tk.Frame(self.frame_quiz, bg=COLOR_BG)
        self.frame_content.pack(expand=True, fill="both", padx=20, pady=20)

        # >> LEFT: Question
        self.frame_quest = tk.Frame(self.frame_content, bg=COLOR_BG)
        self.frame_quest.pack(side="left", fill="both", expand=True)
        
        self.lbl_question = tk.Label(self.frame_quest, text="Waiting for server...", font=("Verdana", 16), 
                                     bg=COLOR_BG, fg="white", wraplength=450, justify="left")
        self.lbl_question.pack(pady=20, anchor="w")
        
        self.option_buttons = []
        for i in range(4):
            btn = tk.Button(self.frame_quest, text=f"-", font=self.font_main,
                            bg=COLOR_BTN, fg="white", activebackground=COLOR_SEC, activeforeground="white",
                            relief="raised", bd=0, width=40, anchor="w", padx=10,
                            command=lambda idx=i: self.send_answer(idx))
            btn.pack(pady=8, fill="x")
            self.option_buttons.append(btn)

        # >> RIGHT: Leaderboard
        self.frame_lb = tk.Frame(self.frame_content, bg=COLOR_SEC, width=250)
        self.frame_lb.pack(side="right", fill="y", padx=(20, 0))
        self.frame_lb.pack_propagate(False) # Force width
        
        tk.Label(self.frame_lb, text="TOP WARRIORS", font=("Impact", 18), bg=COLOR_ACCENT, fg="white").pack(fill="x", pady=0)
        
        self.lbl_score_board = tk.Label(self.frame_lb, text="...", font=("Courier", 12), bg=COLOR_SEC, fg="white", justify="left")
        self.lbl_score_board.pack(pady=10, padx=10, anchor="nw")


    def connect_to_server(self):
        name = self.entry_name.get()
        if not name:
            messagebox.showwarning("Required", "Enter your Warrior Name!")
            return

        self.username = name
        try:
            self.client_socket = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
            self.client_socket.connect((SERVER_IP, SERVER_PORT))
            self.is_connected = True
            
            # Send LOGIN
            login_payload = {"type": "LOGIN", "name": self.username}
            self.client_socket.send(json.dumps(login_payload).encode('utf-8'))
            
            # Switch UI
            self.frame_login.pack_forget()
            self.frame_quiz.pack(fill="both", expand=True)
            self.root.title(f"BrainBattle - {self.username}")
            
            # Start Listener Thread
            self.listen_thread = threading.Thread(target=self.listen_to_server)
            self.listen_thread.daemon = True
            self.listen_thread.start()
            
        except Exception as e:
            messagebox.showerror("Connection Error", f"Server inactive: {e}")

    def listen_to_server(self):
        while self.is_connected:
            try:
                message = self.client_socket.recv(4096).decode('utf-8')
                if not message: break
                
                # Handling sticky packets manually for safety
                raw_msgs = message.replace('}{', '}<split>{').split('<split>')
                for raw in raw_msgs:
                    try:
                        data = json.loads(raw)
                        self.process_server_message(data)
                    except json.JSONDecodeError:
                        pass
                        
            except Exception as e:
                print(e)
                break
        
        if self.is_connected:
            self.root.after(0, lambda: messagebox.showerror("Disconnected", "Connection Lost"))
            self.is_connected = False
            self.root.destroy()

    def process_server_message(self, data):
        msg_type = data.get("type")
        payload = data.get("payload")
        
        if msg_type == "QUESTION":
            self.current_question_id = payload['id']
            # update UI in main thread
            self.root.after(0, lambda: self.update_question_ui(payload['text'], payload['options'], payload['duration']))
            
        elif msg_type == "LEADERBOARD":
            self.root.after(0, lambda: self.update_leaderboard_ui(payload))
            
        elif msg_type == "GAME_OVER":
            self.root.after(0, lambda: messagebox.showinfo("BATTLE ENDED", payload.get("message")))

    def update_question_ui(self, text, options, duration):
        self.lbl_question.config(text=text)
        self.lbl_status.config(text="⚠️ BATTLE IN PROGRESS", fg=COLOR_ACCENT)
        
        # Reset Buttons
        for i, btn in enumerate(self.option_buttons):
            if i < len(options):
                btn.config(text=f"  {options[i]}", state="normal", bg=COLOR_BTN, fg="white")
            else:
                btn.config(text="", state="disabled", bg=COLOR_BG)
        
        # Timer
        self.remaining_time = duration
        self.update_timer()

    def update_timer(self):
        if self.remaining_time >= 0:
            self.lbl_timer.config(text=f"⏱ {self.remaining_time}")
            self.remaining_time -= 1
            self.timer_job = self.root.after(1000, self.update_timer)
        else:
            self.lbl_timer.config(text="TIMEOUT")

    def update_leaderboard_ui(self, leaderboard_data):
        if hasattr(self, 'timer_job'):
            self.root.after_cancel(self.timer_job)
            
        self.lbl_status.config(text="✓ ROUND COMPLETE", fg="green")
        self.lbl_question.config(text="Prepare for next round...")
        
        lb_text = ""
        for i, entry in enumerate(leaderboard_data):
            # Highlight self
            prefix = "►" if entry['name'] == self.username else " "
            lb_text += f"{i+1}. {prefix} {entry['name']:<10} {entry['score']}\n"
        
        self.lbl_score_board.config(text=lb_text)
        
        for btn in self.option_buttons:
            btn.config(state="disabled", bg=COLOR_BG)

    def send_answer(self, index):
        if not self.is_connected or self.current_question_id is None:
            return
            
        # Visual Feedback
        self.option_buttons[index].config(bg=COLOR_ACCENT, fg="black") # Highlight selection
        for btn in self.option_buttons:
             if btn != self.option_buttons[index]:
                 btn.config(state="disabled")
        
        ans_payload = {
            "type": "ANSWER",
            "payload": {
                "question_id": self.current_question_id,
                "answer_index": index
            }
        }
        try:
            self.client_socket.send(json.dumps(ans_payload).encode('utf-8'))
        except:
            pass

if __name__ == "__main__":
    root = tk.Tk()
    app = QuizGameGUI(root)
    root.mainloop()
