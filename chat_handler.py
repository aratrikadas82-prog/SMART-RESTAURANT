import os
import json
import openai
import psycopg2
import numpy as np
import uuid
from datetime import datetime, timedelta
from flask import Flask, request, jsonify
from dotenv import load_dotenv
from flask_cors import CORS

load_dotenv()
openai.api_key = os.getenv("OPENAI_API_KEY")

app = Flask(__name__)
CORS(app)

# Session storage
SESSIONS = {}

DB_PARAMS = {
    "host": "localhost",
    "port": 5432,
    "database": "restaurant_ai",
    "user": "postgres",
    "password": "Souvik2807!"
}

def get_embedding(text):
    response = openai.embeddings.create(
        input=text,
        model="text-embedding-3-large"
    )
    return response.data[0].embedding

def cosine_similarity(a, b):
    a = np.array(a)
    b = np.array(b)
    return np.dot(a, b) / (np.linalg.norm(a) * np.linalg.norm(b))

def dish_json_to_text(dish):
    return (
        f"{dish.get('item', '')}: {dish.get('description', '')} "
        f"Ingredients: {', '.join(dish.get('major_ingredients', []))}. "
        f"Calories: {dish.get('calories', '')}, Protein: {dish.get('protein', '')}g, "
        f"Carbs: {dish.get('carbs', '')}g, Fat: {dish.get('fat', '')}g. "
        f"Cuisine: {dish.get('cuisine_type', '')}. Price: ${dish.get('price', '')}."
    )

def cleanup_old_sessions():
    """Remove expired sessions"""
    global SESSIONS
    cutoff = datetime.now() - timedelta(minutes=30)
    expired = [sid for sid, data in SESSIONS.items() 
               if data.get('last_activity', datetime.now()) < cutoff]
    for sid in expired:
        del SESSIONS[sid]

def get_or_create_session(session_id=None):
    """Get existing session or create new one"""
    global SESSIONS
    cleanup_old_sessions()
    
    if not session_id or session_id not in SESSIONS:
        session_id = str(uuid.uuid4())
        SESSIONS[session_id] = {
            'history': [],
            'last_activity': datetime.now(),
            'booking_context': {}
        }
    
    # Update last activity
    SESSIONS[session_id]['last_activity'] = datetime.now()
    return session_id, SESSIONS[session_id]

def handle_conversational_booking(user_input, session_data):
    """Handle booking with conversation context"""
    booking_context = session_data.get('booking_context', {})
    
    # Check if this is a structured booking
    if is_booking_request(user_input):
        booking_details, error_msg = parse_structured_booking(user_input)
        if error_msg:
            return error_msg, False
        elif booking_details:
            return process_booking(booking_details), True
    
    # Use LLM to extract booking information incrementally
    extracted_info, follow_up = extract_booking_info_with_llm(user_input, booking_context.copy())
    
    if extracted_info:
        # Update booking context
        booking_context.update(extracted_info)
        session_data['booking_context'] = booking_context
        
        # Check if booking is complete
        required_fields = ['customer_name', 'booking_date', 'booking_time', 'party_size']
        if all(field in booking_context for field in required_fields):
            # Complete the booking
            result = process_booking(booking_context)
            session_data['booking_context'] = {}  # Clear after completion
            return result, True
        else:
            return follow_up, False
    
    return follow_up, False

def handle_conversation(user_input, session_id=None):
    """Main conversation handler with context - FIXED VERSION"""
    session_id, session_data = get_or_create_session(session_id)
    
    # Add user message to history
    session_data['history'].append({
        'role': 'user',
        'content': user_input,
        'timestamp': datetime.now().isoformat()
    })
    
    response = ""
    booking_complete = False
    
    # Determine intent and handle accordingly
    if any(keyword in user_input.lower() for keyword in ['book', 'reserve', 'table', 'reservation']):
        # Handle booking conversation - THIS WAS MISSING!
        response, booking_complete = handle_conversational_booking(user_input, session_data)
    elif any(keyword in user_input.lower() for keyword in ['dish', 'recommend', 'menu', 'food', 'eat', 'vegan', 'calorie']):
        # Handle menu recommendations
        response = recommend_dishes(user_input)
    else:
        # General conversation
        response = get_general_response(user_input, session_data)
    
    # Add assistant response to history
    session_data['history'].append({
        'role': 'assistant',
        'content': response,
        'timestamp': datetime.now().isoformat()
    })
    
    # Keep history manageable (last 20 messages)
    if len(session_data['history']) > 20:
        session_data['history'] = session_data['history'][-20:]
    
    return {
        'response': response,
        'session_id': session_id,
        'booking_complete': booking_complete
    }

def process_booking(booking_details):
    """Process the actual booking"""
    table_id = find_available_table(
        booking_details["booking_date"],
        booking_details["booking_time"],
        booking_details["party_size"]
    )
    
    if table_id:
        booking_id = create_booking(booking_details, table_id)
        return f"""✅ **Booking Confirmed!**
**Details:**
- Name: {booking_details['customer_name']}
- Date: {booking_details['booking_date']}
- Time: {booking_details['booking_time']}
- Party Size: {booking_details['party_size']}
- Booking ID: {booking_id}

Thank you for your reservation! We look forward to serving you."""
    else:
        return f"""❌ **No Available Tables**
Sorry, no tables available for your requested time. Would you like to try a different time?"""

def get_general_response(user_input, session_data):
    """Handle general conversation"""
    history_text = ""
    if session_data['history']:
        recent_history = session_data['history'][-6:]
        history_text = "\n".join([f"{msg['role']}: {msg['content']}" 
                                 for msg in recent_history])
    
    prompt = f"""You are a friendly restaurant assistant. Use the conversation history to provide helpful, contextual responses.

Previous Conversation:
{history_text}

Current User Message: {user_input}

Respond helpfully and reference previous conversation when relevant. You can help with:
- Menu recommendations
- Table bookings
- Restaurant information
- General questions
"""
    
    response = openai.chat.completions.create(
        model="gpt-4o",
        messages=[
            {"role": "system", "content": "You are a helpful restaurant assistant."},
            {"role": "user", "content": prompt}
        ],
        max_tokens=300
    )
    
    return response.choices[0].message.content

@app.route("/chat", methods=["POST"])
def chat():
    """Main conversational endpoint"""
    data = request.json
    user_input = data.get("message")
    session_id = data.get("session_id")
    
    if not user_input:
        return jsonify({"error": "Missing 'message' in request"}), 400
    
    # Debug print to see what's happening
    print(f"Received message: {user_input}")
    print(f"Session ID: {session_id}")
    
    result = handle_conversation(user_input, session_id)
    
    # Debug print to see the result
    print(f"Result: {result}")
    
    return jsonify({
        "response": result['response'],
        "session_id": result['session_id'],
        "booking_complete": result['booking_complete']
    })

@app.route("/new_session", methods=["POST"])
def new_session():
    """Create a new conversation session"""
    session_id = str(uuid.uuid4())
    SESSIONS[session_id] = {
        'history': [],
        'last_activity': datetime.now(),
        'booking_context': {}
    }
    return jsonify({"session_id": session_id})

def recommend_dishes(user_query):
    user_embedding = get_embedding(user_query)
    try:
        conn = psycopg2.connect(**DB_PARAMS)
        cur = conn.cursor()
        cur.execute("SELECT id, embedding FROM dishes WHERE embedding IS NOT NULL;")
        similarities = []
        for row in cur.fetchall():
            dish_id, embedding = row
            sim = cosine_similarity(user_embedding, embedding)
            similarities.append((dish_id, sim))

        top_ids = [x[0] for x in sorted(similarities, key=lambda x: x[1], reverse=True)[:5]]
        cur.execute("SELECT info FROM dishes WHERE id = ANY(%s);", (top_ids,))
        top_dishes = [row[0] for row in cur.fetchall()]

    finally:
        cur.close()
        conn.close()

    context_text = "\n\n".join([dish_json_to_text(d) for d in top_dishes])
    recommendation_text = get_llm_recommendation(user_query, context_text)

    # Extract image URLs from the dish info
    dish_images = []
    for dish in top_dishes:
        if isinstance(dish, dict) and 'images' in dish:
            # Handle both single image and multiple images
            images = dish['images']
            if isinstance(images, list) and images:
                dish_images.append(images[0])  # Take first image
            elif isinstance(images, str):
                dish_images.append(images)
            else:
                dish_images.append(None)
        else:
            dish_images.append(None)
    
    return {
        'text': recommendation_text,
        'images': dish_images,
        'dishes': top_dishes
    }

def get_llm_recommendation(user_query, context_text):
    prompt = (
        f"User Query: {user_query}\n\n"
        f"Menu Options:\n{context_text}\n\n"
        "Please recommend dishes that best match the user's preferences, explain the choices, "
        "and answer any follow-up questions."
    )
    response = openai.chat.completions.create(
        model="gpt-4o",
        messages=[
            {"role": "system", "content": "You are a helpful restaurant assistant."},
            {"role": "user", "content": prompt}
        ],
        max_tokens=500
    )
    return response.choices[0].message.content

def find_available_table(booking_date, booking_time, party_size):
    try:
        conn = psycopg2.connect(**DB_PARAMS)
        cur = conn.cursor()
        query = """
            SELECT t.table_id FROM restaurant_tables t
            WHERE t.capacity >= %s AND t.table_id NOT IN (
                SELECT b.table_id FROM bookings b
                WHERE b.booking_date = %s AND b.booking_time = %s AND b.status = 'confirmed'
            )
            ORDER BY t.capacity ASC LIMIT 1;
        """
        cur.execute(query, (party_size, booking_date, booking_time))
        result = cur.fetchone()
        return result[0] if result else None
    finally:
        cur.close()
        conn.close()

def create_booking(details, table_id):
    try:
        conn = psycopg2.connect(**DB_PARAMS)
        cur = conn.cursor()
        insert_query = """
            INSERT INTO bookings (customer_name, booking_date, booking_time, party_size, table_id, status)
            VALUES (%s, %s, %s, %s, %s, 'confirmed') RETURNING booking_id;
        """
        cur.execute(insert_query, (
            details["customer_name"], details["booking_date"],
            details["booking_time"], details["party_size"], table_id
        ))
        booking_id = cur.fetchone()[0]
        conn.commit()
        return booking_id
    finally:
        cur.close()
        conn.close()

def parse_structured_booking(user_input):
    """Parse booking in format: BOOK: Name | Date | Time | Party Size"""
    user_input = user_input.strip()
    
    # Check if it starts with BOOK:
    if not user_input.upper().startswith("BOOK:"):
        return None, None
    
    try:
        # Remove "BOOK:" prefix and split by |
        booking_part = user_input[5:].strip()  # Remove "BOOK:"
        parts = [part.strip() for part in booking_part.split("|")]
        
        if len(parts) != 4:
            return None, "❌ Format: BOOK: [Name] | [Date] | [Time] | [Party Size]\nExample: BOOK: John Smith | 2025-06-12 | 19:00 | 4"
        
        booking_details = {
            "customer_name": parts[0],
            "booking_date": parts[1],
            "booking_time": parts[2],
            "party_size": int(parts[3])
        }
        
        # Basic validation
        if not booking_details["customer_name"]:
            return None, "❌ Customer name cannot be empty"
        
        if booking_details["party_size"] <= 0:
            return None, "❌ Party size must be greater than 0"
        
        return booking_details, None
        
    except ValueError:
        return None, "❌ Party size must be a number"
    except Exception as e:
        return None, f"❌ Booking format error: {str(e)}"

def is_booking_request(user_input):
    """Check if user input is a booking request"""
    return user_input.strip().upper().startswith("BOOK:")

def extract_booking_info_with_llm(user_input, context_state):
    """Fixed version with better error handling and structured prompting"""
    
    # Create a more structured prompt
    prompt = f"""
    You are a restaurant booking assistant. Extract booking information from the user's message.

    User message: "{user_input}"
    Current booking context: {context_state}

    Please extract any booking information and respond with ONLY a valid JSON object in this exact format:
    {{
        "extracted": {{
            "customer_name": "name if provided or null",
            "booking_date": "YYYY-MM-DD if provided or null", 
            "booking_time": "HH:MM if provided or null",
            "party_size": number_if_provided_or_null
        }},
        "follow_up": "question for missing information or null if complete"
    }}

    Rules:
    - Only include fields that were explicitly mentioned
    - Use null for missing information
    - Date format must be YYYY-MM-DD
    - Time format must be HH:MM (24-hour)
    - Party size must be a number
    - Return ONLY the JSON object, no other text
    """

    try:
        response = openai.chat.completions.create(
            model="gpt-4o",
            messages=[
                {
                    "role": "system", 
                    "content": "You are a booking assistant that ONLY responds with valid JSON. Never include explanatory text."
                },
                {"role": "user", "content": prompt}
            ],
            max_tokens=300,
            temperature=0
        )
        
        response_text = response.choices[0].message.content.strip()
        
        # Clean the response to ensure it's valid JSON
        if response_text.startswith('```'):
            response_text = response_text.replace('```json', '').replace('```','')
        
        # Try to parse the JSON
        try:
            parsed = json.loads(response_text)
        except json.JSONDecodeError as e:
            print(f"JSON Parse Error: {e}")
            print(f"Response was: {response_text}")
            # Fallback: try to extract information manually
            return extract_booking_fallback(user_input, context_state)
        
        # Validate the structure
        if not isinstance(parsed, dict) or 'extracted' not in parsed:
            print(f"Invalid structure: {parsed}")
            return extract_booking_fallback(user_input, context_state)
        
        extracted_info = parsed.get('extracted', {})
        follow_up = parsed.get('follow_up')
        
        # Clean up extracted info - remove null values
        cleaned_extracted = {k: v for k, v in extracted_info.items() if v is not None}
        
        if cleaned_extracted:
            # Update context with new information
            context_state.update(cleaned_extracted)
            
            # Check if booking is complete
            required_fields = ['customer_name', 'booking_date', 'booking_time', 'party_size']
            missing_fields = [field for field in required_fields if field not in context_state]
            
            if not missing_fields:
                return context_state, None  # Booking complete
            else:
                if not follow_up:
                    follow_up = f"I still need: {', '.join(missing_fields)}. Can you provide this information?"
                return cleaned_extracted, follow_up
        else:
            # No new information extracted
            if not follow_up:
                follow_up = "I need your name, date, time, and party size for the booking. Can you provide these details?"
            return None, follow_up
            
    except Exception as e:
        print(f"Error in extract_booking_info_with_llm: {e}")
        return extract_booking_fallback(user_input, context_state)

def extract_booking_fallback(user_input, context_state):
    """Fallback method using simple keyword extraction"""
    import re
    
    extracted = {}
    
    # Extract name (look for "I'm", "my name is", etc.)
    name_patterns = [
        r"(?:i'm|my name is|i am|name is|call me)\s+([a-zA-Z\s]+)",
        r"for\s+([a-zA-Z\s]+)(?:\s+please|\s*$)"
    ]
    for pattern in name_patterns:
        match = re.search(pattern, user_input.lower())
        if match and 'customer_name' not in context_state:
            extracted['customer_name'] = match.group(1).strip().title()
            break
    
    # Extract party size
    party_patterns = [
        r"(\d+)\s+(?:people|persons|guests|pax)",
        r"(?:party of|table for|for)\s+(\d+)",
        r"(\d+)\s+(?:of us|in our group)"
    ]
    for pattern in party_patterns:
        match = re.search(pattern, user_input.lower())
        if match and 'party_size' not in context_state:
            extracted['party_size'] = int(match.group(1))
            break
    
    # Extract time
    time_patterns = [
        r"(\d{1,2}):(\d{2})\s*(?:am|pm)?",
        r"(\d{1,2})\s*(?:am|pm)",
        r"(?:at|around)\s+(\d{1,2}):?(\d{2})?"
    ]
    for pattern in time_patterns:
        match = re.search(pattern, user_input.lower())
        if match and 'booking_time' not in context_state:
            hour = int(match.group(1))
            minute = int(match.group(2)) if match.group(2) else 0
            if 'pm' in user_input.lower() and hour < 12:
                hour += 12
            extracted['booking_time'] = f"{hour:02d}:{minute:02d}"
            break
    
    # Extract date (simple patterns)
    if 'tonight' in user_input.lower() and 'booking_date' not in context_state:
        extracted['booking_date'] = datetime.now().strftime('%Y-%m-%d')
    elif 'tomorrow' in user_input.lower() and 'booking_date' not in context_state:
        tomorrow = datetime.now() + timedelta(days=1)
        extracted['booking_date'] = tomorrow.strftime('%Y-%m-%d')
    
    # Generate follow-up message
    required_fields = ['customer_name', 'booking_date', 'booking_time', 'party_size']
    current_info = {**context_state, **extracted}
    missing = [field for field in required_fields if field not in current_info]
    
    if missing:
        missing_readable = [field.replace('_', ' ').title() for field in missing]
        follow_up = f"I need a few more details: {', '.join(missing_readable)}. Can you help me with that?"
    else:
        follow_up = None
    
    return extracted if extracted else None, follow_up

@app.route("/recommend", methods=["POST"])
def recommend():
    data = request.json
    user_query = data.get("query")
    if not user_query:
        return jsonify({"error": "Missing 'query' in request"}), 400
    response = recommend_dishes(user_query)
    return jsonify({"recommendation": response})

@app.route("/book", methods=["POST"])
def book():
    data = request.json
    required_fields = ["customer_name", "booking_date", "booking_time", "party_size"]
    if not all(field in data for field in required_fields):
        return jsonify({"error": f"Missing one of: {required_fields}"}), 400
    table_id = find_available_table(
        data["booking_date"],
        data["booking_time"],
        data["party_size"]
    )
    if table_id:
        booking_id = create_booking(data, table_id)
        return jsonify({"message": "Booking confirmed", "booking_id": booking_id})
    else:
        return jsonify({"message": "No available table for the requested slot."}), 404

if __name__ == "__main__":
    app.run(debug=True)