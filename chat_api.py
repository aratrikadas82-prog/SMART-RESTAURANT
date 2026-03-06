# The fast api endpoint integrated to the react app
# Include https://{server_link}/api/chat to the api endpoint called from the react app
# Run python chat_api.py from this directory
# And then npm start inside the react directory
from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel
from typing import Optional, List
import uuid
from datetime import datetime, timedelta

from chat_handler import (
    handle_conversational_booking,
    recommend_dishes,
    get_general_response
)

app = FastAPI()

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

class ChatRequest(BaseModel):
    message: str
    session_id: Optional[str] = None

class ChatResponse(BaseModel):
    response: str
    session_id: str
    booking_complete: bool = False
    images: Optional[List[str]] = None
    dish_names: Optional[List[str]] = None

SESSIONS = {}

def cleanup_old_sessions():
    cutoff = datetime.now() - timedelta(minutes=30)
    expired = [sid for sid, data in SESSIONS.items() 
               if data.get('last_activity', datetime.now()) < cutoff]
    for sid in expired:
        del SESSIONS[sid]

def get_or_create_session(session_id=None):
    cleanup_old_sessions()
    
    if not session_id or session_id not in SESSIONS:
        session_id = str(uuid.uuid4())
        SESSIONS[session_id] = {
            'history': [],
            'last_activity': datetime.now(),
            'booking_context': {}
        }
    
    SESSIONS[session_id]['last_activity'] = datetime.now()
    return session_id, SESSIONS[session_id]

@app.post("/api/chat", response_model=ChatResponse)
async def chat_endpoint(request: ChatRequest):
    try:
        session_id, session_data = get_or_create_session(request.session_id)
        
        # Add user message to history
        session_data['history'].append({
            'role': 'user',
            'content': request.message,
            'timestamp': datetime.now().isoformat()
        })
        
        response = ""
        booking_complete = False
        images = None
        dish_names = None
        
        # Handle different types of requests
        user_input_lower = request.message.lower()
        
        if any(keyword in user_input_lower for keyword in ['book', 'reserve', 'table', 'reservation']):
            response, booking_complete = handle_conversational_booking(request.message, session_data)
        elif any(keyword in user_input_lower for keyword in ['dish', 'recommend', 'menu', 'food', 'eat', 'vegan', 'calorie']):
            recommendation_result = recommend_dishes(request.message)
            if isinstance(recommendation_result, dict):
                response = recommendation_result['text']
                images = recommendation_result['images']
                if 'dishes' in recommendation_result:
                    dish_names = []
                    for dish in recommendation_result['dishes']:
                        if isinstance(dish, dict):
                            dish_names.append(dish.get('item', 'Unknown Dish'))
                        else:
                            dish_names.append("Unknown Dish")
            else:
                response = recommendation_result
        else:
            response = get_general_response(request.message, session_data)
        
        # Add assistant response to history
        session_data['history'].append({
            'role': 'assistant',
            'content': response,
            'timestamp': datetime.now().isoformat(),
            'images': images,
            'dish_names': dish_names
        })
        
        # Keep history manageable
        if len(session_data['history']) > 20:
            session_data['history'] = session_data['history'][-20:]
        
        return ChatResponse(
            response=response,
            session_id=session_id,
            booking_complete=booking_complete,
            images=images,
            dish_names=dish_names
        )
        
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))

if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=8000)
