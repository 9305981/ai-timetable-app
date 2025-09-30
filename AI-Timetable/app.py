from flask import Flask, render_template, request, redirect, url_for, send_from_directory
import threading
import os
from timetable_logic import run_evolution # Import our AI engine

app = Flask(__name__)

# --- Staff Login Credentials ---
STAFF_CREDENTIALS = {
    'Arpita': '1234',
    'Sanskriti': '1222'
}

# --- Global variables to track state ---
generation_progress = 0
total_generations = 0
best_fitness_so_far = 0.0
is_generating = False
error_message = None

def update_progress_callback(gen, total_gen, fitness, error=None):
    """Callback function to update global progress variables."""
    global generation_progress, total_generations, best_fitness_so_far, is_generating, error_message
    generation_progress = gen
    total_generations = total_gen
    best_fitness_so_far = fitness
    if error:
        error_message = error
        is_generating = False

def run_generation_in_background():
    """Wrapper to run our AI in a separate thread."""
    global is_generating, error_message
    is_generating = True
    error_message = None
    run_evolution(update_progress_callback, filename="timetable_preview.html")
    is_generating = False

@app.route('/')
def home():
    """Serves the main home page with portals."""
    return render_template('index.html')

@app.route('/timetable')
def timetable():
    """Serves the PUBLISHED timetable page for students."""
    if os.path.exists('timetable.html'):
        return send_from_directory('.', 'timetable.html')
    else:
        return """
        <div style='font-family: sans-serif; text-align: center; padding-top: 50px;'>
            <h1>Timetable Not Available</h1>
            <p>The weekly timetable has not been published by the faculty yet.</p>
            <a href='/'>&larr; Back to Home Page</a>
        </div>
        """

@app.route('/admin', methods=['GET', 'POST'])
def admin():
    """Handles the staff admin page and multi-user login."""
    if request.method == 'POST':
        username = request.form.get('username')
        password = request.form.get('password')
        if username in STAFF_CREDENTIALS and STAFF_CREDENTIALS[username] == password:
            return render_template('admin_panel.html')
        else:
            error = "Invalid username or password. Please try again."
            return render_template('admin_login.html', error=error)
    return render_template('admin_login.html')

@app.route('/generate', methods=['POST'])
def generate():
    """Starts the AI generation process."""
    if not is_generating:
        if os.path.exists("timetable_preview.html"):
             os.remove("timetable_preview.html")
        thread = threading.Thread(target=run_generation_in_background)
        thread.start()
    return redirect(url_for('admin'))

@app.route('/status')
def status():
    """Provides progress updates to the admin page."""
    if error_message:
        return {"status": "error", "message": error_message}
    if is_generating:
        return {
            "status": "running", "progress": generation_progress,
            "total": total_generations, "fitness": f"{best_fitness_so_far:.4f}"
        }
    elif os.path.exists('timetable_preview.html'):
        return {"status": "pending_verification"}
    else:
        return {"status": "idle"}

@app.route('/preview')
def preview():
    """Serves the PREVIEW timetable for faculty verification."""
    if os.path.exists('timetable_preview.html'):
        return send_from_directory('.', 'timetable_preview.html')
    else:
        return "No timetable generated yet. Please generate a new one first.", 404

@app.route('/publish', methods=['POST'])
def publish():
    """Publishes the preview timetable, making it live for students."""
    if os.path.exists('timetable_preview.html'):
        # This command replaces the destination file if it exists, fixing the error.
        os.replace('timetable_preview.html', 'timetable.html')
    # Redirect to the new success page instead of the admin panel
    return redirect(url_for('publish_success'))

# ⭐ NEW ROUTE FOR SUCCESS PAGE ⭐
@app.route('/publish_success')
def publish_success():
    """Shows a confirmation page after a successful publish."""
    return render_template('publish_success.html')

if __name__ == '__main__':
    app.run(debug=True)

