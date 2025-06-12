import React, { useEffect } from 'react';
import './RestaurantHomepage.css';

const RestaurantHomepage = () => {
  useEffect(() => {
    const links = document.querySelectorAll('a[href^="#"]');
    links.forEach(link => {
      link.addEventListener('click', (e) => {
        e.preventDefault();
        const target = document.querySelector(link.getAttribute('href'));
        if (target) {
          target.scrollIntoView({ behavior: 'smooth' });
        }
      });
    });

    // Add scroll effect to navbar
    const navbar = document.querySelector('.navbar');
    const handleScroll = () => {
      if (window.scrollY > 50) {
        navbar.style.background = 'rgba(31, 41, 55, 0.95)';
        navbar.style.backdropFilter = 'blur(10px)';
      } else {
        navbar.style.background = 'linear-gradient(135deg, #1f2937 0%, #374151 100%)';
        navbar.style.backdropFilter = 'none';
      }
    };

    window.addEventListener('scroll', handleScroll);

    // Cleanup event listeners
    return () => {
      window.removeEventListener('scroll', handleScroll);
      links.forEach(link => {
        link.removeEventListener('click', () => {});
      });
    };
  }, []);

  return (
    <>
      {/* Navigation Header */}
      <nav className="navbar">
        <div className="nav-container">
          <div className="nav-logo">
            <h2>🍽️ Bella Vista</h2>
          </div>
          <ul className="nav-menu">
            <li><a href="#home">Home</a></li>
            <li><a href="#menu">Menu</a></li>
            <li><a href="#about">About</a></li>
            <li><a href="#contact">Contact</a></li>
          </ul>
        </div>
      </nav>

      {/* Hero Section */}
      <section id="home" className="hero">
        <div className="hero-content">
          <h1>Authentic Italian Cuisine</h1>
          <p>Experience the finest flavors of Italy in the heart of the city</p>
          <div className="hero-buttons">
            <button className="btn-primary">View Menu</button>
            <button className="btn-secondary">Book Table</button>
          </div>
        </div>
        <div className="hero-image">
          <div className="food-showcase">
            <div className="food-card">🍝 Fresh Pasta</div>
            <div className="food-card">🍕 Wood-fired Pizza</div>
            <div className="food-card">🥗 Garden Salads</div>
          </div>
        </div>
      </section>

      {/* Features Section */}
      <section className="features">
        <div className="container">
          <h2>Why Choose Bella Vista?</h2>
          <div className="features-grid">
            <div className="feature-card">
              <div className="feature-icon">👨‍🍳</div>
              <h3>Expert Chefs</h3>
              <p>Our master chefs bring authentic Italian recipes to your table</p>
            </div>
            <div className="feature-card">
              <div className="feature-icon">🌱</div>
              <h3>Fresh Ingredients</h3>
              <p>We source the finest local and imported ingredients daily</p>
            </div>
            <div className="feature-card">
              <div className="feature-icon">🤖</div>
              <h3>AI Assistant</h3>
              <p>Get personalized recommendations and easy table booking</p>
            </div>
          </div>
        </div>
      </section>

      {/* Menu Preview */}
      <section id="menu" className="menu-preview">
        <div className="container">
          <h2>Popular Dishes</h2>
          <div className="menu-grid">
            <div className="menu-item">
              <div className="menu-image">🍝</div>
              <h3>Spaghetti Carbonara</h3>
              <p>Classic Roman pasta with eggs, cheese, and pancetta</p>
              <span className="price">$18</span>
            </div>
            <div className="menu-item">
              <div className="menu-image">🍕</div>
              <h3>Margherita Pizza</h3>
              <p>Fresh mozzarella, tomatoes, and basil on crispy crust</p>
              <span className="price">$16</span>
            </div>
            <div className="menu-item">
              <div className="menu-image">🥗</div>
              <h3>Caesar Salad</h3>
              <p>Crisp romaine with parmesan and house-made dressing</p>
              <span className="price">$12</span>
            </div>
          </div>
        </div>
      </section>

      {/* Call to Action */}
      <section className="cta-section">
        <div className="container">
          <h2>Ready to Experience Bella Vista?</h2>
          <p>Try our AI assistant for personalized recommendations and instant table booking!</p>
          <div className="cta-highlight">
            <span className="cta-arrow">👇</span>
            <p>Click the chat button in the bottom-right corner!</p>
          </div>
        </div>
      </section>

      {/* Footer */}
      <footer className="footer">
        <div className="container">
          <div className="footer-content">
            <div className="footer-section">
              <h3>🍽️ Bella Vista</h3>
              <p>Bringing authentic Italian flavors to your table since 1985</p>
            </div>
            <div className="footer-section">
              <h4>Contact</h4>
              <p>📍 123 Italian Street, City</p>
              <p>📞 (555) 123-4567</p>
              <p>✉️ info@bellavista.com</p>
            </div>
            <div className="footer-section">
              <h4>Hours</h4>
              <p>Mon-Thu: 11am-10pm</p>
              <p>Fri-Sat: 11am-11pm</p>
              <p>Sunday: 12pm-9pm</p>
            </div>
          </div>
        </div>
      </footer>
    </>
  );
};

export default RestaurantHomepage;
