#!/usr/bin/env python
from flask import Flask, jsonify, request
from .roaster import Roaster, MIN_FAN_LEVEL
import atexit

# Create the Flask app
app = Flask(__name__)

# Global Roaster instance
roaster = None

def initialize_roaster():
    """
    Initializes the global roaster instance.
    This function will be called before the first request.
    """
    global roaster
    if roaster is None:
        try:
            roaster = Roaster(db_file='roaster.db')
            print("Roaster initialized successfully.")
        except Exception as e:
            print(f"Failed to initialize Roaster: {e}")
            # If initialization fails, we should not run the app.
            # In a real production app, you might have more robust error handling.
            raise

@app.before_first_request
def setup():
    initialize_roaster()

# Ensure GPIO cleanup is handled when the app exits
@atexit.register
def cleanup():
    if roaster:
        print("Application is shutting down. Cleaning up GPIO...")
        roaster.close()

# --- API Endpoints ---

@app.route('/api/status', methods=['GET'])
def get_status():
    if not roaster:
        return jsonify({"error": "Roaster not initialized"}), 500
    return jsonify(roaster.get_status())

@app.route('/api/fan', methods=['POST'])
def set_fan():
    if not roaster:
        return jsonify({"error": "Roaster not initialized"}), 500

    data = request.get_json()
    if not data or 'level' not in data:
        return jsonify({"error": "Missing 'level' in request body"}), 400

    try:
        level = int(data['level'])
        status = roaster.set_fan_level(level)
        return jsonify(status)
    except ValueError as e:
        return jsonify({"error": str(e)}), 400
    except Exception as e:
        return jsonify({"error": f"An unexpected error occurred: {e}"}), 500

@app.route('/api/heat', methods=['POST'])
def set_heat():
    if not roaster:
        return jsonify({"error": "Roaster not initialized"}), 500

    data = request.get_json()
    if not data or 'level' not in data:
        return jsonify({"error": "Missing 'level' in request body"}), 400

    try:
        level = int(data['level'])
        status = roaster.set_heat_level(level)
        return jsonify(status)
    except (ValueError, PermissionError) as e:
        return jsonify({"error": str(e)}), 400
    except Exception as e:
        return jsonify({"error": f"An unexpected error occurred: {e}"}), 500

@app.route('/api/cool', methods=['POST'])
def cool_down():
    if not roaster:
        return jsonify({"error": "Roaster not initialized"}), 500
    status = roaster.cool()
    return jsonify(status)

@app.route('/api/stop', methods=['POST'])
def stop_roaster():
    if not roaster:
        return jsonify({"error": "Roaster not initialized"}), 500
    status = roaster.stop()
    return jsonify(status)

# --- Main execution ---
if __name__ == '__main__':
    # Note: For development, Flask's built-in server is fine.
    # For production on a Raspberry Pi, a more robust WSGI server like Gunicorn would be recommended.
    app.run(host='0.0.0.0', port=5000)
