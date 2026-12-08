#!/bin/bash
# Start the Telegram Bot in the background
python bot.py &

# Start the Flask Web App with Gunicorn
gunicorn app:app
