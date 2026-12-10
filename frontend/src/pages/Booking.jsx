
import { useState } from 'react'
import { Link, useLocation } from 'react-router-dom'
import logo from '../assets/Logo.png'
import '../styles/Auth.css'
const WEATHER_SERVICE_URL = 'https://didactic-space-dollop-r7665rp9p9g5cwvx5-8001.app.github.dev/'
const BOOKING_SERVICE_URL = 'https://didactic-space-dollop-r7665rp9p9g5cwvx5-8003.app.github.dev'

function Booking() {
  const location = useLocation()
  const room = location.state?.room
  const [bookingDate, setBookingDate] = useState('')
  const [weather, setWeather] = useState(null)
  const [weatherError, setWeatherError] = useState('')
  const [weatherLoading, setWeatherLoading] = useState(false)
  const [bookingLoading, setBookingLoading] = useState(false)
  const [bookingError, setBookingError] = useState('')
  const [bookingConfirmation, setBookingConfirmation] = useState(null)
  const today = new Date().toLocaleDateString('en-CA')

  
async function fetchWeather(date) {
  setWeather(null)
  setWeatherError('')

  if (!date || !room) return

  setWeatherLoading(true)

  try {
    const response = await fetch(
      `${WEATHER_SERVICE_URL}forecast?location=${encodeURIComponent(room.location)}&date=${date}`
    )

    const data = await response.json()

    if (!response.ok) {
      throw new Error(data.detail || 'Unable to retrieve weather forecast.')
    }

    setWeather(data)
  } catch (error) {
    setWeatherError(error.message)
  } finally {
    setWeatherLoading(false)
  }
}

async function confirmBooking() {
  setBookingError('')
  setBookingConfirmation(null)

  const token = localStorage.getItem('access_token')

  if (!token) {
    setBookingError('Please log in before booking a room.')
    return
  }

  if (!bookingDate) {
    setBookingError('Please select a booking date.')
    return
  }

  setBookingLoading(true)

  try {
    const response = await fetch(
      `${BOOKING_SERVICE_URL}/bookings`,
      {
        method: 'POST',
        headers: {
          'Content-Type': 'application/json',
          Authorization: `Bearer ${token}`,
        },
        body: JSON.stringify({
          room_id: room.id,
          booking_date: bookingDate,
        }),
      }
    )

    const data = await response.json()

    if (!response.ok) {
      throw new Error(data.detail || 'Unable to complete booking.')
    }

    setBookingConfirmation(data)
  } catch (error) {
    setBookingError(error.message)
  } finally {
    setBookingLoading(false)
  }
}


function calculateWeatherAdjustment(temp) {
  const difference = Math.abs(temp - 20)

  if (difference <= 2) return 0
  if (difference <= 5) return 10
  if (difference <= 10) return 20
  if (difference <= 20) return 30

  return 50
}

const adjustment = weather
  ? calculateWeatherAdjustment(weather.temp)
  : null

const finalPrice = weather
  ? room.base_price * (1 + adjustment / 100)
  : null

  if (!room) {
    return (
      <div className="auth-page">
        <header className="auth-header">
          <Link to="/" className="logo">
            <img src={logo} alt="Celestial Logo" className="logo-icon" />
            <span>Celestial</span>
          </Link>
        </header>

        <main className="auth-container">
          <div className="auth-card">
            <h1>Room not selected</h1>
            <p className="auth-description">
              Please choose a room before making a booking.
            </p>
            <Link to="/rooms" className="auth-button">
              Explore Rooms
            </Link>
          </div>
        </main>
      </div>
    )
  }

  return (
    <div className="auth-page">
      <header className="auth-header">
        <Link to="/" className="logo">
          <img src={logo} alt="Celestial Logo" className="logo-icon" />
          <span>Celestial</span>
        </Link>
        <Link to="/rooms" className="auth-switch">
          Back to Rooms
        </Link>
      </header>

      <main className="auth-container">
        <div className="auth-card">
          <span className="eyebrow">COMPLETE YOUR BOOKING</span>
          <h1>Book Your Room</h1>
          <p className="auth-description">
            Review your selected room and choose your booking date.
          </p>

          <div className="booking-details">
            <h2>{room.name}</h2>
            <p><strong>Location:</strong> {room.location}</p>
            <p><strong>Capacity:</strong> {room.capacity} people</p>
            <p><strong>Base price:</strong> £{room.base_price}</p>
          </div>

          <div className="form-group">
            <label htmlFor="bookingDate">Booking date</label>
            <input
              id="bookingDate"
              type="date"
              min={today}
              value={bookingDate}
              onChange={(event) => {
                const selectedDate = event.target.value
                setBookingDate(selectedDate)
                fetchWeather(selectedDate)
              }}
            />
          </div>

          {weatherLoading && <p>Checking the weather...</p>}

          {weatherError && (
            <p role="alert">{weatherError}</p>
          )}

          {weather && (
            <div className="booking-details">
              <h2>Weather Forecast</h2>

              <p>Temperature: {weather.temp}°C</p>

              <p>Weather adjustment: {adjustment}%</p>

              <p>
                <strong>Final booking price: £{finalPrice.toFixed(2)}</strong>
              </p>
            </div>
          )}

          <p className="auth-description">
            Weather-adjusted pricing will be calculated once you select a date.
          </p>

          {bookingError && (
            <p role="alert">{bookingError}</p>
          )}

          {bookingConfirmation && (
            <div className="booking-details">
              <h2>Booking Confirmed! 🎉</h2>
              <p>Room: {bookingConfirmation.room}</p>
              <p>Date: {bookingConfirmation.booking_date}</p>
              <p>Temperature: {bookingConfirmation.temperature}°C</p>
              <p>
                <strong>
                  Final price: £{bookingConfirmation.final_price.toFixed(2)}
                </strong>
              </p>
              <p>Your booking has been saved successfully.</p>
            </div>
          )}

          <button
            className="auth-submit"
            type="button"
            onClick={confirmBooking}
            disabled={!bookingDate || !weather || bookingLoading}
          >
            {bookingLoading ? 'Confirming Booking...' : 'Confirm Booking'}
          </button>
        </div>
      </main>
    </div>
  )

}

export default Booking
