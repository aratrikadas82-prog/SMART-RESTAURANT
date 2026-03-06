import React, { useState, useEffect, useRef } from 'react';
import { Send, MessageCircle, X, RotateCcw } from 'lucide-react';
import './RestaurantChatWidget.css';

const RestaurantChatWidget = ({ 
  apiEndpoint = 'http://3.87.143.73:8000/api/chat',
  position = 'bottom-right',
  primaryColor = '#4F46E5'
}) => {
  const [isOpen, setIsOpen] = useState(false);
  const [messages, setMessages] = useState([]);
  const [inputValue, setInputValue] = useState('');
  const [isLoading, setIsLoading] = useState(false);
  const [sessionId, setSessionId] = useState(null);
  const messagesEndRef = useRef(null);

  const scrollToBottom = () => {
    messagesEndRef.current?.scrollIntoView({ behavior: "smooth" });
  };

  useEffect(() => {
    scrollToBottom();
  }, [messages]);

  const handleSendMessage = async () => {
    if (!inputValue.trim()) return;

    const userMessage = {
      role: 'user',
      content: inputValue,
      timestamp: new Date().toISOString()
    };

    setMessages(prev => [...prev, userMessage]);
    setInputValue('');
    setIsLoading(true);

    try {
      const response = await fetch(apiEndpoint, {
        method: 'POST',
        headers: {
          'Content-Type': 'application/json',
        },
        body: JSON.stringify({
          message: inputValue,
          session_id: sessionId
        })
      });

      const data = await response.json();
      
      setSessionId(data.session_id);
      
      const assistantMessage = {
        role: 'assistant',
        content: data.response,
        timestamp: new Date().toISOString(),
        images: data.images,
        dish_names: data.dish_names
      };

      setMessages(prev => [...prev, assistantMessage]);
    } catch (error) {
      console.error('Error sending message:', error);
      setMessages(prev => [...prev, {
        role: 'assistant',
        content: 'Sorry, I encountered an error. Please try again.',
        timestamp: new Date().toISOString()
      }]);
    } finally {
      setIsLoading(false);
    }
  };

  const handleNewChat = () => {
    setMessages([]);
    setSessionId(null);
  };

  const toggleChat = () => {
    setIsOpen(!isOpen);
  };

  return (
    <div className={`restaurant-chat-widget ${position}`}>
      {/* Chat Toggle Button */}
      {!isOpen && (
        <button 
          className="chat-toggle-btn"
          onClick={toggleChat}
          style={{ backgroundColor: primaryColor }}
        >
          <MessageCircle size={24} />
        </button>
      )}

      {/* Chat Window */}
      {isOpen && (
        <div className="chat-window">
          {/* Header */}
          <div className="chat-header" style={{ backgroundColor: primaryColor }}>
            <div className="header-content">
              <h3>🍽️ Restaurant Assistant</h3>
              <p>Ask for recommendations or book a table</p>
            </div>
            <div className="header-actions">
              <button onClick={handleNewChat} className="header-btn">
                <RotateCcw size={16} />
              </button>
              <button onClick={toggleChat} className="header-btn">
                <X size={16} />
              </button>
            </div>
          </div>

          {/* Messages */}
          <div className="chat-messages">
            {messages.length === 0 && (
              <div className="welcome-message">
                <p>👋 Welcome! I can help you with:</p>
                <ul>
                  <li>🍕 Dish recommendations</li>
                  <li>📅 Table reservations</li>
                  <li>❓ General questions</li>
                </ul>
                <div className="example-queries">
                  <button onClick={() => setInputValue("I want vegan Italian food under 400 calories")}>
                    Vegan recommendations
                  </button>
                  <button onClick={() => setInputValue("Book a table for 4 people tonight")}>
                    Book a table
                  </button>
                </div>
              </div>
            )}

            {messages.map((message, index) => (
              <div key={index} className={`message ${message.role}`}>
                <div className="message-content">
                  <p>{message.content}</p>
                  
                  {/* Display images for dish recommendations */}
                  {message.images && message.images.length > 0 && (
                    <div className="dish-images">
                      <h4>Recommended Dishes:</h4>
                      <div className="images-grid">
                        {message.images.map((img, imgIndex) => (
                          img && (
                            <div key={imgIndex} className="dish-item">
                              <img 
                                src={img} 
                                alt={message.dish_names?.[imgIndex] || `Dish ${imgIndex + 1}`}
                                onError={(e) => {
                                  e.target.style.display = 'none';
                                }}
                              />
                              <span className="dish-name">
                                {message.dish_names?.[imgIndex] || `Dish ${imgIndex + 1}`}
                              </span>
                            </div>
                          )
                        ))}
                      </div>
                    </div>
                  )}
                </div>
                <span className="message-time">
                  {new Date(message.timestamp).toLocaleTimeString([], {
                    hour: '2-digit',
                    minute: '2-digit'
                  })}
                </span>
              </div>
            ))}

            {isLoading && (
              <div className="message assistant">
                <div className="message-content">
                  <div className="typing-indicator">
                    <span></span>
                    <span></span>
                    <span></span>
                  </div>
                </div>
              </div>
            )}
            <div ref={messagesEndRef} />
          </div>

          {/* Input */}
          <div className="chat-input">
            <input
              type="text"
              value={inputValue}
              onChange={(e) => setInputValue(e.target.value)}
              placeholder="Type your message..."
              onKeyPress={(e) => e.key === 'Enter' && handleSendMessage()}
              disabled={isLoading}
            />
            <button 
              onClick={handleSendMessage}
              disabled={isLoading || !inputValue.trim()}
              style={{ backgroundColor: primaryColor }}
            >
              <Send size={16} />
            </button>
          </div>
        </div>
      )}
    </div>
  );
};

export default RestaurantChatWidget;
