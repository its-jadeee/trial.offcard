import tkinter as tk
from tkinter import messagebox
import os
import json
import random
import local_auth

DATA_DIR = "instance"
os.makedirs(DATA_DIR, exist_ok=True)


def get_data_file(user_id):
    return os.path.join(DATA_DIR, f"flashcard_data_{user_id}.json")


def load_data(user_id):
    data_path = get_data_file(user_id)
    if os.path.exists(data_path):
        try:
            with open(data_path, "r", encoding="utf-8") as f:
                return json.load(f)
        except Exception:
            pass
    return {
        "profile": {"name": "Student"},
        "decks": {},
        "statistics": {"total_quizzes": 0, "total_correct": 0, "total_incorrect": 0},
    }


def save_data(data, user_id):
    data_path = get_data_file(user_id)
    with open(data_path, "w", encoding="utf-8") as f:
        json.dump(data, f, indent=2)


class LocalLoginWindow(tk.Tk):
    def __init__(self, on_login_success):
        super().__init__()
        self.on_login_success = on_login_success
        self.mode = "login"
        self.title("Flashcard App — Login")
        self.geometry("360x300")
        self.resizable(False, False)
        self.build_ui()

    def build_ui(self):
        frame = tk.Frame(self, padx=16, pady=16)
        frame.pack(fill="both", expand=True)

        self.title_label = tk.Label(frame, text="Login", font=("Segoe UI", 16, "bold"))
        self.title_label.pack(pady=(0, 14))

        tk.Label(frame, text="Username:").pack(anchor="w")
        self.username_entry = tk.Entry(frame)
        self.username_entry.pack(fill="x", pady=4)

        tk.Label(frame, text="Password:").pack(anchor="w")
        self.password_entry = tk.Entry(frame, show="*")
        self.password_entry.pack(fill="x", pady=4)

        self.message_label = tk.Label(frame, text="", fg="red")
        self.message_label.pack(pady=6)

        self.action_button = tk.Button(frame, text="Login", width=12, command=self.on_action)
        self.action_button.pack(pady=(4, 8))

        self.switch_button = tk.Button(frame, text="Switch to Sign Up", command=self.on_switch)
        self.switch_button.pack()

    def on_action(self):
        username = self.username_entry.get().strip()
        password = self.password_entry.get().strip()
        if not username or not password:
            self.message_label.config(text="Enter username and password.")
            return

        if self.mode == "login":
            if local_auth.verify_login(username, password):
                self.on_login_success(username)
                self.destroy()
            else:
                self.message_label.config(text="Invalid username or password.")
        else:
            success, message = local_auth.create_user(username, password)
            if success:
                messagebox.showinfo("Success", "Account created. Please log in.")
                self.switch_to_login()
            else:
                self.message_label.config(text=message)

    def on_switch(self):
        if self.mode == "login":
            self.switch_to_signup()
        else:
            self.switch_to_login()

    def switch_to_signup(self):
        self.mode = "signup"
        self.title_label.config(text="Sign Up")
        self.action_button.config(text="Create Account")
        self.switch_button.config(text="Switch to Login")
        self.message_label.config(text="")

    def switch_to_login(self):
        self.mode = "login"
        self.title_label.config(text="Login")
        self.action_button.config(text="Login")
        self.switch_button.config(text="Switch to Sign Up")
        self.message_label.config(text="")


class FlashcardApp(tk.Tk):
    def __init__(self, user_id):
        super().__init__()
        self.user_id = user_id
        self.data = load_data(user_id)
        self.quiz_state = None
        self.title(f"Flashcard App — {user_id}")
        self.geometry("760x520")
        self.minsize(720, 500)
        self.build_ui()
        self.protocol("WM_DELETE_WINDOW", self.on_close)

    def build_ui(self):
        container = tk.Frame(self)
        container.pack(fill="both", expand=True)

        sidebar = tk.Frame(container, width=180, padx=8, pady=8)
        sidebar.pack(side="left", fill="y")

        self.main_frame = tk.Frame(container, padx=12, pady=12)
        self.main_frame.pack(side="right", fill="both", expand=True)

        buttons = [
            ("Home", self.show_home),
            ("Decks", self.show_decks),
            ("Add Card", self.show_add_card),
            ("Quiz", self.show_quiz_selector),
        ]

        for label, command in buttons:
            btn = tk.Button(sidebar, text=label, width=18, command=command)
            btn.pack(pady=6)

        self.show_home()

    def clear_main(self):
        for widget in self.main_frame.winfo_children():
            widget.destroy()

    def show_home(self):
        self.clear_main()
        tk.Label(self.main_frame, text="Welcome to Flashcard App", font=("Segoe UI", 18, "bold")).pack(anchor="w")
        profile = self.data.get("profile", {})
        name = profile.get("name", "Student")
        tk.Label(self.main_frame, text=f"Hello, {name}!").pack(anchor="w", pady=(4, 10))

        decks = self.data.get("decks", {})
        deck_count = len(decks)
        card_count = sum(len(cards) for cards in decks.values())
        stats = self.data.get("statistics", {})

        tk.Label(self.main_frame, text=f"Decks: {deck_count}").pack(anchor="w")
        tk.Label(self.main_frame, text=f"Cards: {card_count}").pack(anchor="w")
        tk.Label(self.main_frame, text=f"Quizzes taken: {stats.get('total_quizzes', 0)}").pack(anchor="w")

    def show_decks(self):
        self.clear_main()
        tk.Label(self.main_frame, text="My Decks", font=("Segoe UI", 16, "bold")).pack(anchor="w")

        decks = self.data.get("decks", {})
        if not decks:
            tk.Label(self.main_frame, text="No decks yet. Use Add Card to create one.").pack(anchor="w", pady=10)
            return

        for deck_name, cards in decks.items():
            frame = tk.Frame(self.main_frame, pady=6)
            frame.pack(fill="x", anchor="w")
            tk.Label(frame, text=f"{deck_name} ({len(cards)} cards)", font=("Segoe UI", 12, "bold")).pack(side="left")
            tk.Button(frame, text="Quiz", command=lambda name=deck_name: self.start_quiz(name)).pack(side="right")
            tk.Button(frame, text="Delete", command=lambda name=deck_name: self.delete_deck(name)).pack(side="right", padx=4)

    def delete_deck(self, deck_name):
        if messagebox.askyesno("Delete Deck", f"Delete '{deck_name}'?"):
            self.data["decks"].pop(deck_name, None)
            save_data(self.data, self.user_id)
            self.show_decks()

    def show_add_card(self):
        self.clear_main()
        tk.Label(self.main_frame, text="Add Flashcard", font=("Segoe UI", 16, "bold")).pack(anchor="w")

        form = tk.Frame(self.main_frame, pady=10)
        form.pack(anchor="w")

        tk.Label(form, text="Deck name:").grid(row=0, column=0, sticky="w")
        self.deck_entry = tk.Entry(form, width=30)
        self.deck_entry.grid(row=0, column=1, pady=4)

        tk.Label(form, text="Question:").grid(row=1, column=0, sticky="w")
        self.question_entry = tk.Entry(form, width=50)
        self.question_entry.grid(row=1, column=1, pady=4)

        tk.Label(form, text="Answer:").grid(row=2, column=0, sticky="w")
        self.answer_entry = tk.Entry(form, width=50)
        self.answer_entry.grid(row=2, column=1, pady=4)

        tk.Button(self.main_frame, text="Save Card", command=self.add_card).pack(pady=10)

    def add_card(self):
        deck_name = self.deck_entry.get().strip()
        question = self.question_entry.get().strip()
        answer = self.answer_entry.get().strip()

        if not deck_name or not question or not answer:
            messagebox.showwarning("Missing information", "Deck, question, and answer are required.")
            return

        decks = self.data.setdefault("decks", {})
        decks.setdefault(deck_name, []).append({"question": question, "answer": answer})
        save_data(self.data, self.user_id)
        messagebox.showinfo("Saved", f"Card added to '{deck_name}'.")
        self.deck_entry.delete(0, tk.END)
        self.question_entry.delete(0, tk.END)
        self.answer_entry.delete(0, tk.END)

    def show_quiz_selector(self):
        self.clear_main()
        tk.Label(self.main_frame, text="Choose a deck for quiz", font=("Segoe UI", 16, "bold")).pack(anchor="w")

        decks = self.data.get("decks", {})
        if not decks:
            tk.Label(self.main_frame, text="No decks found. Add cards first.").pack(anchor="w", pady=10)
            return

        for deck_name in decks:
            tk.Button(self.main_frame, text=deck_name, width=24,
                      command=lambda name=deck_name: self.start_quiz(name)).pack(pady=4, anchor="w")

    def start_quiz(self, deck_name):
        cards = self.data.get("decks", {}).get(deck_name, [])
        if not cards:
            messagebox.showinfo("No cards", "This deck has no cards.")
            return

        self.quiz_state = {
            "deck": deck_name,
            "cards": cards.copy(),
            "index": 0,
            "correct": 0,
            "incorrect": 0,
        }
        random.shuffle(self.quiz_state["cards"])
        self.show_quiz_card()

    def show_quiz_card(self):
        self.clear_main()
        state = self.quiz_state
        card = state["cards"][state["index"]]

        tk.Label(self.main_frame, text=f"Quiz: {state['deck']}", font=("Segoe UI", 16, "bold")).pack(anchor="w")
        tk.Label(self.main_frame, text=f"Card {state['index']+1} of {len(state['cards'])}").pack(anchor="w", pady=(0, 10))

        tk.Label(self.main_frame, text="Question:", font=("Segoe UI", 12, "bold")).pack(anchor="w")
        tk.Label(self.main_frame, text=card["question"], wraplength=620).pack(anchor="w", pady=(0, 10))

        tk.Button(self.main_frame, text="Show Answer", command=lambda: self.show_answer(card)).pack(pady=(0, 10))
        tk.Button(self.main_frame, text="Correct", width=12, command=lambda: self.record_answer(True)).pack(side="left", padx=6)
        tk.Button(self.main_frame, text="Incorrect", width=12, command=lambda: self.record_answer(False)).pack(side="left", padx=6)

        tk.Label(self.main_frame, text=f"Correct: {state['correct']}    Incorrect: {state['incorrect']}").pack(anchor="w", pady=(14, 0))

    def show_answer(self, card):
        messagebox.showinfo("Answer", card["answer"])

    def record_answer(self, correct):
        state = self.quiz_state
        if correct:
            state["correct"] += 1
        else:
            state["incorrect"] += 1

        state["index"] += 1
        if state["index"] >= len(state["cards"]):
            self.end_quiz()
        else:
            self.show_quiz_card()

    def end_quiz(self):
        state = self.quiz_state
        total = len(state["cards"])
        score = state["correct"]
        self.data.setdefault("statistics", {})
        stats = self.data["statistics"]
        stats["total_quizzes"] = stats.get("total_quizzes", 0) + 1
        stats["total_correct"] = stats.get("total_correct", 0) + score
        stats["total_incorrect"] = stats.get("total_incorrect", 0) + (total - score)
        save_data(self.data, self.user_id)

        self.clear_main()
        tk.Label(self.main_frame, text="Quiz Complete", font=("Segoe UI", 16, "bold")).pack(anchor="w")
        tk.Label(self.main_frame, text=f"Score: {score} / {total}").pack(anchor="w", pady=(8, 10))
        tk.Button(self.main_frame, text="Back to Home", command=self.show_home).pack(pady=4)
        tk.Button(self.main_frame, text="Try Again", command=lambda: self.start_quiz(state["deck"])) .pack(pady=4)

    def on_close(self):
        save_data(self.data, self.user_id)
        self.destroy()


if __name__ == "__main__":
    def on_login(username):
        app = FlashcardApp(username)
        app.mainloop()

    login_window = LocalLoginWindow(on_login)
    login_window.mainloop()