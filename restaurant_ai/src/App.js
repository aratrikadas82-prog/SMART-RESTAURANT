import React from 'react';
import './App.css';
import RestaurantHomepage from './components/RestaurantHomepage';
import RestaurantChatWidget from './components/RestaurantChatWidget';

function App() {
  return (
    <div className="App">
      <RestaurantHomepage />
      
      {/* Chat Widget */}
      <RestaurantChatWidget 
        apiEndpoint="http://3.87.143.73:8000/api/chat"
        primaryColor="#D97706"
        position="bottom-right"
      />
    </div>
  );
}

export default App;
