import { useState } from 'react'
import logo from './assets/Logo.png'
import { Link } from 'react-router-dom'
import './App.css'

function Home() {
  const [isLoggedIn, setIsLoggedIn] = useState(
    !!localStorage.getItem('access_token')
  )
  return (
    <div className="app">
      <header className="navbar">
        <a href="#" className="logo">
          <img src={logo} alt="Celestial Logo" className="logo-icon" />
          <span>Celestial</span>
        </a>

        <nav className="nav-links">
          <a href="#home">Home</a>
          <a href="#features">Features</a>
          <a href="#about">About</a>
        </nav>

        <nav className="account-nav">
          
          {isLoggedIn ? (
            <>
              <Link to="/my-bookings" className="account-link">
                My Bookings
              </Link>

              {localStorage.getItem('role') === 'admin' && (
                <Link to="/admin" className="account-link">
                  Admin Dashboard
                </Link>
              )}

              <button
                className="logout-button"
                onClick={() => {
                  localStorage.removeItem('access_token')
                  localStorage.removeItem('username')
                  localStorage.removeItem('role')
                  setIsLoggedIn(false)
                }}
              >
                Logout
              </button>
            </>
          ) : (
            <>
              <Link to="/login" className="account-link">Login</Link>
              <Link to="/register" className="get-started-button">Get Started</Link>
            </>
          )}
        </nav>
      </header>

      <main>
        <section className="hero" id="home">
          <div className="hero-content">
            <span className="eyebrow">CONFERENCE ROOM BOOKING</span>
            <h1>Find the perfect space for your next meeting.</h1>
            <p>
              Discover conference rooms, check availability and book
              the right space for your team — all in one place.
            </p>

            <div className="hero-actions">
              <Link to="/rooms" className="primary-button">
                Explore rooms <span>→</span>
              </Link>
              <a href="#features" className="secondary-button">
                Learn more
              </a>
            </div>

            <div className="hero-note">
              <span className="status-dot"></span>
              Simple, convenient conference room booking
            </div>
          </div>

          <div className="hero-visual">
            <div className="visual-card">
              <div className="visual-top">
                <span>MEETING SPACE</span>
                <span className="available">Available</span>
              </div>
              <div className="meeting-room">
                <div className="room-window"></div>
                <div className="room-table">
                  <div className="table-line"></div>
                </div>
                <div className="chair chair-one"></div>
                <div className="chair chair-two"></div>
                <div className="chair chair-three"></div>
                <div className="chair chair-four"></div>
              </div>
              <div className="visual-bottom">
                <div>
                  <strong>Designed for collaboration</strong>
                  <p>Spaces that bring people together.</p>
                </div>
                <span className="visual-arrow">↗</span>
              </div>
            </div>
            <div className="floating-tag">Your next meeting starts here ✦</div>
          </div>
        </section>

        <section className="features" id="features">
          <div className="section-heading">
            <span className="eyebrow">WHY CELESTIAL?</span>
            <h2>Everything you need to book with confidence.</h2>
          </div>

          <div className="feature-grid">
            <article className="feature-card">
              <span className="feature-icon">⌕</span>
              <h3>Find a room</h3>
              <p>Explore conference locations and rooms to find a space that suits your needs.</p>
            </article>

            <article className="feature-card">
              <span className="feature-icon">☀</span>
              <h3>Weather-aware pricing</h3>
              <p>See how the weather affects the price of your selected conference room.</p>
            </article>

            <article className="feature-card">
              <span className="feature-icon">✓</span>
              <h3>Easy booking</h3>
              <p>Book a room for the full day and keep track of your reservations.</p>
            </article>
          </div>
        </section>

        <section className="bottom-cta" id="about">
          <div>
            <span className="eyebrow">READY TO GET STARTED?</span>
            <h2>Your next great meeting begins with the right space.</h2>
          </div>
          <Link to="/rooms" className="primary-button">Find your room →</Link>
        </section>
      </main>

      <footer className="footer">
        <a href="#" className="logo">
          <img src={logo} alt="Celestial Logo" className="logo-icon" />
          <span>Celestial</span>
        </a>

        <div className="footer-middle">
          <p>Making conference room booking simple.</p>
        
          <ul className="socials">
            <li><a href="#" aria-label="Facebook"><i className="fa-brands fa-facebook-f"></i></a></li>
            <li><a href="#" aria-label="Twitter"><i className="fa-brands fa-x-twitter"></i></a></li>
            <li><a href="#" aria-label="Google"><i className="fa-brands fa-google"></i></a></li>
            <li><a href="#" aria-label="YouTube"><i className="fa-brands fa-youtube"></i></a></li>
            <li><a href="#" aria-label="LinkedIn"><i className="fa-brands fa-linkedin-in"></i></a></li>
          </ul>
        </div>  
        <span>Copyright © 2026 All Rights Reserved</span>
      </footer>
    </div>
  )
}

export default Home
