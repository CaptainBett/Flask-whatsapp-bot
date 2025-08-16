from flask import Flask, request, Response
from twilio.twiml.messaging_response import MessagingResponse
import os
from dotenv import load_dotenv
import logging

# Load environment variables
load_dotenv()

app = Flask(__name__)
app.logger.setLevel(logging.INFO)

# Twilio configuration (not used directly here, but useful for outbound API calls)
TWILIO_ACCOUNT_SID = os.getenv('TWILIO_ACCOUNT_SID')
TWILIO_AUTH_TOKEN = os.getenv('TWILIO_AUTH_TOKEN')
TWILIO_WHATSAPP_NUMBER = 'whatsapp:' + os.getenv('TWILIO_PHONE_NUMBER')

# Global state dictionary
conversation_states = {}

@app.route('/')
def home():
    return "WhatsApp Bot is running!"

@app.route('/webhook', methods=['POST'])
def whatsapp_webhook():
    """Handle incoming WhatsApp messages"""
    try:
        # Get message data from Twilio
        sender = request.form.get('From')
        message_body = (request.form.get('Body') or "").strip().lower()
        app.logger.info(f"Received message from {sender}: {message_body}")

        # Initialize conversation state if new user
        if sender not in conversation_states:
            conversation_states[sender] = {'state': 'START', 'data': {}}

        # Get current state
        current_state = conversation_states[sender]['state']

        # Process message based on state
        if current_state == 'START':
            response = handle_start_state(sender, message_body)
        elif current_state == 'AWAITING_NAME':
            response = handle_name_state(sender, message_body)
        elif current_state == 'AWAITING_CONFIRMATION':
            response = handle_confirmation_state(sender, message_body)
        else:
            response = handle_unknown_state(sender)

        return Response(str(response), content_type='application/xml')

    except Exception as e:
        app.logger.error(f"Error processing message: {str(e)}")
        return Response(str(create_response("⚠️ Sorry, something went wrong. Please try again later.")),
                        content_type='application/xml')

def handle_start_state(sender, message):
    """Handle initial interaction"""
    if any(word in message for word in ['hello', 'hi', 'start']):
        conversation_states[sender] = {'state': 'AWAITING_NAME', 'data': {}}
        return create_response("👋 Hello! I'm your WhatsApp bot.\nWhat's your name?")
    else:
        return create_response("Welcome! Type 'hello' to start a conversation.")

def handle_name_state(sender, message):
    """Handle name collection"""
    if message:
        name = message.capitalize()
        conversation_states[sender]['data']['name'] = name
        conversation_states[sender]['state'] = 'AWAITING_CONFIRMATION'
        return create_response(
            f"Nice to meet you, {name}!\nIs this your first time using a WhatsApp bot? (yes/no)"
        )
    return create_response("Please tell me your name.")

def handle_confirmation_state(sender, message):
    """Handle confirmation response"""
    if message in ['yes', 'y']:
        response = "Awesome! 🎉 Welcome to the world of chatbots."
    elif message in ['no', 'n']:
        response = "Great! You're already a pro. 👍"
    else:
        return create_response("Please answer with 'yes' or 'no'.")

    # Reset conversation after confirmation
    name = conversation_states[sender]['data'].get('name', 'friend')
    conversation_states[sender] = {'state': 'START', 'data': {}}
    return create_response(f"{response}\n\nHow else can I help you, {name}?")

def handle_unknown_state(sender):
    """Handle unrecognized states"""
    conversation_states[sender] = {'state': 'START', 'data': {}}
    return create_response("I got a bit lost 🤔. Let's start over. Type 'hello' to begin.")

def create_response(text):
    """Create TwiML response with proper formatting"""
    response = MessagingResponse()
    response.message(text)
    return response

if __name__ == '__main__':
    app.run(host='0.0.0.0', port=5000, debug=True)
