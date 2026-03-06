// ChatWidget.jsx
import React, { useState, useEffect, useRef } from 'react';
import './ChatWidget.css';

const ChatWidget = () => {
  const [isOpen, setIsOpen] = useState(false);
  const [messages, setMessages] = useState([]);
  const [inputValue, setInputValue] = useState('');
  const [sessionId, setSessionId] = useState(null);
  const [isLoading, setIsLoading] = useState(false);
  const messagesEndRef = useRef(null);

  // Initialize session when widget mounts
  useEffect(() => {
    initializeSession();
  }, []);

  const initializeSession = async () => {
    try {
      const response = await fetch('http://localhost:8000/api/new_session', {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' }
      });
      const data = await response.json();
      setSessionId(data.session_id);
      
      // Add welcome message
      setMessages([{
        type: 'bot',
        content: "Hi! I'm Marco, your dining assistant. I can help you explore our menu, make recommendations, or book a table. What sounds good today?",
        timestamp: new Date()
      }]);
    } catch (error) {
      console.error('Failed to initialize session:', error);
    }
  };

  const sendMessage = async (message) => {
    if (!message.trim() || !sessionId || isLoading) return;

    const userMessage = {
      type: 'user',
      content: message,
      timestamp: new Date()
    };
    
    setMessages(prev => [...prev, userMessage]);
    setInputValue('');
    setIsLoading(true);

    try {
      const response = await fetch('http://localhost:8000/api/chat', {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({
          message: message,
          session_id: sessionId
        })
      });

      const data = await response.json();
      
      // Handle different response types from your Flask API
      const botMessage = {
        type: 'bot',
        content: data.response,
        timestamp: new Date(),
        booking_complete: data.booking_complete
      };

      // Check if response is JSON (enhanced recommendations)
      try {
        const parsedResponse = JSON.parse(data.response);
        if (parsedResponse.message) {
          botMessage.content = parsedResponse.message;
          botMessage.visual_elements = parsedResponse.visual_elements;
          botMessage.cart_suggestions = parsedResponse.cart_suggestions;
        }
      } catch (e) {
        // Response is plain text, use as-is
      }

      setMessages(prev => [...prev, botMessage]);
      
      if (data.booking_complete) {
        // Add a follow-up message for completed bookings
        setTimeout(() => {
          setMessages(prev => [...prev, {
            type: 'bot',
            content: "Is there anything else I can help you with today? Perhaps some menu recommendations?",
            timestamp: new Date()
          }]);
        }, 1000);
      }

    } catch (error) {
      setMessages(prev => [...prev, {
        type: 'bot',
        content: "I'm sorry, I'm having trouble connecting right now. Please try again in a moment.",
        timestamp: new Date()
      }]);
    } finally {
      setIsLoading(false);
    }
  };

  const scrollToBottom = () => {
    messagesEndRef.current?.scrollIntoView({ behavior: "smooth" });
  };

  useEffect(() => {
    scrollToBottom();
  }, [messages]);

  const renderMessage = (message, index) => {
    const isBot = message.type === 'bot';
    
    return (
      <div key={index} className={`message ${isBot ? 'bot-message' : 'user-message'}`}>
        <div className="message-content">
          {message.content}
          
          {/* Render visual elements for enhanced recommendations */}
          {message.visual_elements && message.visual_elements.map((element, idx) => (
            <div key={idx} className="visual-element">
              {element.type === 'dish_image' && (
                <div className="dish-image-container">
                  <img 
                    src={element.image_url} 
                    alt={element.dish_name}
                    className="dish-image"
                  />
                  <p className="dish-caption">{element.caption}</p>
                </div>
              )}
            </div>
          ))}
          
          {/* Render cart suggestions */}
          {message.cart_suggestions && message.cart_suggestions.length > 0 && (
            <div className="cart-suggestions">
              <h4>Suggested Items:</h4>
              {message.cart_suggestions.map((item, idx) => (
                <div key={idx} className="cart-suggestion">
                  <span className="dish-name">{item.dish_name}</span>
                  <span className="price">${item.price}</span>
                  {item.special_note && (
                    <p className="special-note">{item.special_note}</p>
                  )}
                </div>
              ))}
            </div>
          )}
        </div>
        <div className="message-time">
          {message.timestamp.toLocaleTimeString([], { hour: '2-digit', minute: '2-digit' })}
        </div>
      </div>
    );
  };

  return (
    <div className="chat-widget">
      {/* Chat Button */}
      <button 
        className={`chat-toggle ${isOpen ? 'open' : ''}`}
        onClick={() => setIsOpen(!isOpen)}
      >
        {isOpen ? '✕' : '💬'}
      </button>

      {/* Chat Window */}
      {isOpen && (
        <div className="chat-window">
          <div className="chat-header">
            <h3>Marco's Bistro Assistant</h3>
            <p>Ask about our menu or book a table!</p>
          </div>
          
          <div className="chat-messages">
            {messages.map((message, index) => renderMessage(message, index))}
            {isLoading && (
              <div className="message bot-message">
                <div className="typing-indicator">
                  <span></span><span></span><span></span>
                </div>
              </div>
            )}
            <div ref={messagesEndRef} />
          </div>
          
          <div className="chat-input">
            <input
              type="text"
              value={inputValue}
              onChange={(e) => setInputValue(e.target.value)}
              onKeyPress={(e) => e.key === 'Enter' && sendMessage(inputValue)}
              placeholder="Type your message..."
              disabled={isLoading}
            />
            <button 
              onClick={() => sendMessage(inputValue)}
              disabled={isLoading || !inputValue.trim()}
            >
              Send
            </button>
          </div>
          
          <div className="booking-help">
            <small>💡 Try: "Book a table for 4 tonight at 7pm" or "What's your best pasta?"</small>
          </div>
        </div>
      )}
    </div>
  );
};

export default ChatWidget;
