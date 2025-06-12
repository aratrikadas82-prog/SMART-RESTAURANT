# python -m streamlit run d:/Simplia/Restaurant_AI/restaurant_frontend.py

import streamlit as st
import uuid
from datetime import datetime, timedelta
import os
from dotenv import load_dotenv

# Import all necessary functions from chat_handler_new
from chat_handler import (
    handle_conversation,
    cleanup_old_sessions,
    get_or_create_session,
    handle_conversational_booking,
    process_booking,
    get_general_response,
    recommend_dishes,
    DB_PARAMS
)

load_dotenv()

st.set_page_config(page_title="Restaurant Assistant Bot", page_icon="🍽️")

# Streamlit-specific session management functions
def get_streamlit_session(session_id=None):
    """Get or create session for Streamlit (uses st.session_state instead of global SESSIONS)"""
    if "sessions" not in st.session_state:
        st.session_state.sessions = {}
    
    # Clean up old sessions
    cutoff = datetime.now() - timedelta(minutes=30)
    expired = [sid for sid, data in st.session_state.sessions.items() 
               if data.get('last_activity', datetime.now()) < cutoff]
    for sid in expired:
        del st.session_state.sessions[sid]
    
    if not session_id or session_id not in st.session_state.sessions:
        session_id = str(uuid.uuid4())
        st.session_state.sessions[session_id] = {
            'history': [],
            'last_activity': datetime.now(),
            'booking_context': {}
        }
    
    # Update last activity
    st.session_state.sessions[session_id]['last_activity'] = datetime.now()
    return session_id, st.session_state.sessions[session_id]

def handle_streamlit_conversation(user_input, session_id=None):
    """Streamlit-specific conversation handler"""
    session_id, session_data = get_streamlit_session(session_id)

    # Add user message to history
    session_data['history'].append({
        'role': 'user',
        'content': user_input,
        'timestamp': datetime.now().isoformat()
    })

    response = ""
    booking_complete = False
    images = None
    dish_names = None

    # Determine intent and handle accordingly
    if any(keyword in user_input.lower() for keyword in ['book', 'reserve', 'table', 'reservation']):
        # Handle booking conversation
        response, booking_complete = handle_conversational_booking(user_input, session_data)
    elif any(keyword in user_input.lower() for keyword in ['dish', 'recommend', 'menu', 'food', 'eat', 'vegan', 'calorie']):
        # Handle menu recommendations
        recommendation_result = recommend_dishes(user_input)
        if isinstance(recommendation_result, dict):
            response = recommendation_result['text']
            images = recommendation_result['images']
            # Extract dish names from the dishes data
            if 'dishes' in recommendation_result:
                dish_names = []
                for dish in recommendation_result['dishes']:
                    if isinstance(dish, dict):
                        name = dish.get('item')
                        dish_names.append(name)
                    else:
                        dish_names.append("Unknown Dish")
        else:
            response = recommendation_result
    else:
        # General conversation
        response = get_general_response(user_input, session_data)

    # Add assistant response to history
    session_data['history'].append({
        'role': 'assistant',
        'content': response,
        'timestamp': datetime.now().isoformat(),
        'images': images,
        'dish_names': dish_names
    })

    # Keep history manageable (last 20 messages)
    if len(session_data['history']) > 20:
        session_data['history'] = session_data['history'][-20:]

    return {
        'response': response,
        'session_id': session_id,
        'booking_complete': booking_complete,
        'images': images,
        'dish_names': dish_names
    }

# Streamlit UI
st.title("🍽️ Restaurant Assistant Bot")

#st.markdown("""
#You can:
#- Ask for dish recommendations (e.g., *"I want vegan Italian food under 400 calories"*)
#- Book a table conversationally (e.g., *"I'd like to book a table for dinner"*)
#- Continue conversations with context from previous messages
#""")

# Initialize session state
if "current_session_id" not in st.session_state:
    st.session_state.current_session_id = None

if "display_history" not in st.session_state:
    st.session_state.display_history = []

# Sidebar for session management
with st.sidebar:
    st.header("Session Management")
    if st.button("🔄 Start New Conversation"):
        st.session_state.current_session_id = None
        st.session_state.display_history = []
        st.rerun()
    
    if st.session_state.current_session_id:
        st.write(f"**Session ID:** `{st.session_state.current_session_id[:8]}...`")
        
        # Show conversation context
        if "sessions" in st.session_state and st.session_state.current_session_id in st.session_state.sessions:
            session_data = st.session_state.sessions[st.session_state.current_session_id]
            if session_data.get('booking_context'):
                st.write("**Booking in Progress:**")
                for key, value in session_data['booking_context'].items():
                    st.write(f"- {key.replace('_', ' ').title()}: {value}")

# Chat interface
user_input = st.chat_input("Talk to the restaurant assistant...")

# Handle user input
if user_input:
    # Handle the conversation using Streamlit-specific handler
    result = handle_streamlit_conversation(user_input, st.session_state.current_session_id)

    # Update session ID
    st.session_state.current_session_id = result['session_id']

    # Add to display history with dish names
    st.session_state.display_history.append(("user", user_input, None, None))
    st.session_state.display_history.append((
        "assistant", 
        result['response'], 
        result.get('images'),
        result.get('dish_names')
    ))

    # Show success message for completed bookings
    if result['booking_complete']:
        st.success("🎉 Booking completed successfully!")
        st.balloons()

# Display conversation history with images and dish names
for item in st.session_state.display_history:
    if len(item) == 4:
        speaker, msg, images, dish_names = item
    elif len(item) == 3:
        speaker, msg, images = item
        dish_names = None
    else:
        speaker, msg = item
        images = None
        dish_names = None
    
    if speaker == "user":
        with st.chat_message("user"):
            st.markdown(msg)
    else:
        with st.chat_message("assistant"):
            st.markdown(msg)
            
            # Display images if available
        if images:
            st.markdown("**Recommended Dishes:**")
            # Filter out None images and get corresponding names
            valid_images = [(img, name) for img, name in zip(
                images,
                dish_names if dish_names else [f"Dish {i+1}" for i in range(len(images))]
            ) if img is not None]
            
            # Create rows of images with max 3 columns per row
            if valid_images:
                images_per_row = 3
                for i in range(0, len(valid_images), images_per_row):
                    # Get the current batch of images for this row
                    current_batch = valid_images[i:i + images_per_row]
                    
                    # Create columns for this row
                    cols = st.columns(len(current_batch))
                    
                    # Display images in the current row
                    for col_idx, (img_url, dish_name) in enumerate(current_batch):
                        try:
                            with cols[col_idx]:
                                st.image(img_url, width=200, caption=dish_name)
                        except Exception as e:
                            st.error(f"Could not load image for {dish_name}: {str(e)}")
                            
# Show example interactions
if not st.session_state.display_history:
    st.markdown("""
    **Structured Booking Format:**
    - `BOOK: [Name] | [Date] | [Time] | [Party Size]`
    - Example: `BOOK: John Smith | 2025-06-12 | 19:00 | 4`
    """)

# Footer with additional information
st.markdown("---")