from flask import Flask, render_template, request, redirect, url_for, session
from dotenv import load_dotenv
import os
import cohere

# Load environment variables
load_dotenv()
cohere_api_key = os.getenv("COHERE_API_KEY")

# Initialize Cohere client
co = cohere.Client(cohere_api_key)

# Flask setup
app = Flask(__name__)
app.secret_key = 'supersecretkey'

@app.route('/')
def home():
    return render_template('index.html')

@app.route('/start-quiz', methods=['POST'])
def start_quiz():
    topic = request.form['topic']
    count = request.form['count']
    difficulty = request.form.get('difficulty', 'medium')

    prompt = f"""
Generate {count} multiple-choice questions (MCQs) on the topic: "{topic}" with difficulty level: {difficulty}.
Each question should:
- Have 4 options labeled A to D
- Mention the correct answer (letter only)
- Give a short explanation

Format:
Q1: <question>
A. ...
B. ...
C. ...
D. ...
Answer: B
Explanation: ...
"""

    response = co.chat(message=prompt, model="command-r-plus")
    quiz_text = response.text
    session['quiz'] = quiz_text
    return redirect(url_for('quiz'))

@app.route('/quiz')
def quiz():
    raw_quiz = session.get('quiz', '')

    questions = []
    lines = [l for l in raw_quiz.split('\n') if l.strip()]
    q = {}
    for line in lines:
        if line.startswith('Q'):
            if q: questions.append(q)
            q = {'question': line, 'options': []}
        elif line.startswith(('A.', 'B.', 'C.', 'D.')):
            q['options'].append(line)
        elif line.startswith('Answer'):
            q['answer'] = line.split(':')[-1].strip()
        elif line.startswith('Explanation'):
            q['explanation'] = line.split(':')[-1].strip()
    if q: questions.append(q)

    return render_template('quiz.html', questions=questions)

@app.route('/submit', methods=['POST'])
def submit():
    user_answers = request.form.to_dict()
    raw_quiz = session.get('quiz', '')

    questions = []
    lines = [l for l in raw_quiz.split('\n') if l.strip()]
    q = {}
    for line in lines:
        if line.startswith('Q'):
            if q: questions.append(q)
            q = {'question': line, 'options': []}
        elif line.startswith(('A.', 'B.', 'C.', 'D.')):
            q['options'].append(line)
        elif line.startswith('Answer'):
            q['answer'] = line.split(':')[-1].strip()
        elif line.startswith('Explanation'):
            q['explanation'] = line.split(':')[-1].strip()
    if q: questions.append(q)

    score = 0
    for i, q in enumerate(questions):
        key = f'q{i}'
        q['user_answer'] = user_answers.get(key, 'Not Answered')
        q['correct'] = q['user_answer'] == q['answer']
        if q['correct']:
            score += 1

    return render_template('result.html', questions=questions, score=score, total=len(questions))

if __name__ == '__main__':
    app.run(debug=True)
