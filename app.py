from flask import Flask, render_template, request
from flask_socketio import SocketIO, emit
import threading


app = Flask(__name__)
app.config['SECRET_KEY'] = 'kahoot_secret!'
socketio = SocketIO(app, cors_allowed_origins="*")
countdown_timer = None    # We need a global variable to hold our background timer thread

# --- GAME STATE ---
game_state = {
    "current_question_index": -1,
    "players": {},
    "answers_received": 0,
    "current_counts": {"A": 0, "B": 0, "C": 0, "D": 0}, # Tracks bar chart tallies
    "phase": "lobby" # Can be: "lobby", "question", "results"
}

# --- QUIZ DATA ---
QUIZ = [
    {
        "question": "What language runs inside a web browser?",
        "choices": {"A": "Python", "B": "PHP", "C": "JavaScript", "D": "C++"},
        "correct": "C"
    },
    {
        "question": "Which framework are we using for WebSockets right now?",
        "choices": {"A": "Django", "B": "Flask-SocketIO", "C": "Laravel", "D": "FastAPI"},
        "correct": "B"
    }
]

@app.route('/')
def player_route(): return render_template('player.html')

@app.route('/host')
def host_route(): return render_template('host.html')


# --- SOCKET EVENTS ---

@socketio.on('join_game')
def handle_join(data):
    player_name = data['name']
    game_state['players'][request.sid] = {"name": player_name, "score": 0, "last_answer": None}
    emit('update_player_list', list(game_state['players'].values()), broadcast=True)


@socketio.on('next_action')
def handle_next_action():
    global countdown_timer
    idx = game_state['current_question_index']
    
    # MOVE TO NEXT QUESTION
    if game_state['phase'] in ["lobby", "results"]:
        game_state['current_question_index'] += 1
        idx = game_state['current_question_index']
        
        if idx < len(QUIZ):
            game_state['phase'] = "question"
            game_state['answers_received'] = 0
            game_state['current_counts'] = {"A": 0, "B": 0, "C": 0, "D": 0}
            
            for p_sid in game_state['players']:
                game_state['players'][p_sid]['last_answer'] = None
                
            emit('show_question_host', {"question": QUIZ[idx]["question"], "choices": QUIZ[idx]["choices"]}, broadcast=True)
            emit('show_buttons_player', broadcast=True)
            
            # --- START PYTHON BACKGROUND TIMER ---
            # If an old timer exists, cancel it first
            if countdown_timer:
                countdown_timer.cancel()
            # Start a fresh 20-second background thread
            countdown_timer = threading.Timer(20.0, auto_timeout_round)
            countdown_timer.start()
            
        else:
            leaderboard = sorted(game_state['players'].values(), key=lambda x: x['score'], reverse=True)
            emit('game_over', {"leaderboard": leaderboard}, broadcast=True)
            
    # HOST MANUALLY CLICKS "SHOW RESULTS" EARLY
    elif game_state['phase'] == "question":
        if countdown_timer:
            countdown_timer.cancel() # Stop the background countdown thread since host ended it early
        auto_timeout_round() # Run the result calculation immediately


@socketio.on('submit_answer')
def handle_answer(data):
    idx = game_state['current_question_index']
    if game_state['phase'] != "question": return # Ignore answers if time is up
    
    player_choice = data['choice']
    
    if request.sid in game_state['players'] and game_state['players'][request.sid]['last_answer'] is None:
        game_state['players'][request.sid]['last_answer'] = player_choice
        game_state['current_counts'][player_choice] += 1
        game_state['answers_received'] += 1
        emit('update_answer_count', {"count": game_state['answers_received']}, broadcast=True)


def auto_timeout_round():
    """ This runs automatically inside Python when 20 seconds expire """
    global countdown_timer
    print("Time is up! Triggering results automatically.")
    
    # If the phase is still "question", forcefully close it
    if game_state['phase'] == "question":
        game_state['phase'] = "results"
        idx = game_state['current_question_index']
        correct_answer = QUIZ[idx]['correct']
        
        # Calculate scores
        for p_sid, p_data in game_state['players'].items():
            if p_data['last_answer'] == correct_answer:
                p_data['score'] += 100
                socketio.emit('round_result', {"status": "correct", "score": p_data['score']}, to=p_sid)
            else:
                socketio.emit('round_result', {"status": "incorrect", "score": p_data['score']}, to=p_sid)
                
        # Reveal to host screen
        socketio.emit('show_results_host', {
            "correct": correct_answer,
            "counts": game_state['current_counts']
        })
        

if __name__ == '__main__':
    socketio.run(app, host='0.0.0.0', port=5000, debug=True)
