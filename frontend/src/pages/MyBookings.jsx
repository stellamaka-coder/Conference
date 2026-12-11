
import { useEffect, useState } from 'react'
import { Link } from 'react-router-dom'
import logo from '../assets/Logo.png'
import '../styles/Auth.css'

function MyBookings() {
  const [bookings, setBookings] = useState([])
  const [loading, setLoading] = useState(true)
  const [error, setError] = useState('')

  async function fetchBookings() {
    const token = localStorage.getItem('access_token')

    if (!token) {
      setError('Please log in to view your bookings.')
      setLoading(false)
      return
    }

    try {
      const response = await fetch('/api/bookings/bookings', {
        headers: {
          Authorization: `Bearer ${token}`,
        },
      })

      const data = await response.json()

      if (!response.ok) {
        throw new Error(data.detail || 'Unable to load bookings.')
      }

      setBookings(data.bookings || [])
    } catch (error) {
      setError(error.message)
    } finally {
      setLoading(false)
    }
  }

  useEffect(() => {
    fetchBookings()
  }, [])

  async function cancelBooking(bookingId) {
    if (!window.confirm('Are you sure you want to cancel this booking?')) {
      return
    }

    const token = localStorage.getItem('access_token')

    try {
      const response = await fetch(
        `/api/bookings/bookings/${bookingId}/cancel`,
        {
          method: 'PATCH',
          headers: {
            Authorization: `Bearer ${token}`,
          },
        }
      )

      const data = await response.json()

      if (!response.ok) {
        throw new Error(data.detail || 'Unable to cancel booking.')
      }

      await fetchBookings()
    } catch (error) {
      setError(error.message)
    }
  }

  return (
    <div className="auth-page">
      <header className="auth-header">
        <Link to="/" className="logo">
          <img src={logo} alt="Celestial Logo" className="logo-icon" />
          <span>Celestial</span>
        </Link>

        <nav>
          <Link to="/" className="auth-switch">Home</Link>
          <Link to="/rooms" className="auth-switch">Explore Rooms</Link>
        </nav>
      </header>

      <main className="auth-container">
        <div className="auth-card">
          <span className="eyebrow">YOUR ACCOUNT</span>
          <h1>My Bookings</h1>
          <p className="auth-description">
            View and manage your conference room reservations.
          </p>

          {loading && <p>Loading your bookings...</p>}
          {error && <p role="alert">{error}</p>}

          {!loading && !error && bookings.length === 0 && (
            <div className="booking-details">
              <p>You haven't made any bookings yet.</p>
              <Link to="/rooms" className="auth-button">
                Find a Room
              </Link>
            </div>
          )}

          {!loading && bookings.map((booking) => (
            <div className="booking-details" key={booking.booking_id}>
              <h2>{booking.room}</h2>
              <p><strong>Location:</strong> {booking.location}</p>
              <p><strong>Date:</strong> {booking.booking_date}</p>
              <p><strong>Temperature:</strong> {booking.temperature}°C</p>
              <p>
                <strong>Final price:</strong> £
                {Number(booking.final_price).toFixed(2)}
              </p>
              <p>
                <strong>Status:</strong> {booking.status || 'confirmed'}
              </p>

              {booking.status !== 'cancelled' && (
                <button
                  type="button"
                  className="auth-submit"
                  onClick={() => cancelBooking(booking.booking_id)}
                >
                  Cancel Booking
                </button>
              )}

              {booking.status === 'cancelled' && (
                <p>This booking has been cancelled.</p>
              )}
            </div>
          ))}
        </div>
      </main>
    </div>
  )
}

export default MyBookings
