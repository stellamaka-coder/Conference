
import { useEffect, useState } from 'react'
import { Link, useNavigate } from 'react-router-dom'
import logo from '../assets/Logo.png'
import '../styles/Auth.css'

function AdminDashboard() {
  const navigate = useNavigate()
  const [bookings, setBookings] = useState([])
  const [loading, setLoading] = useState(true)
  const [error, setError] = useState('')

  const token = localStorage.getItem('access_token')

  async function fetchBookings() {
    setLoading(true)
    setError('')

    try {
      const response = await fetch('/api/bookings/admin/bookings', {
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
    if (!token) {
      navigate('/login')
      return
    }

    if (localStorage.getItem('role') !== 'admin') {
      setError('Administrator access required.')
      setLoading(false)
      return
    }

    fetchBookings()
  }, [])

  async function cancelBooking(bookingId) {
    if (!window.confirm('Are you sure you want to cancel this booking?')) {
      return
    }

    try {
      const response = await fetch(
        `/api/bookings/admin/bookings/${bookingId}/cancel`,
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
    <div className="admin-page">
      <header className="auth-header">
        <Link to="/" className="logo">
          <img src={logo} alt="Celestial Logo" className="logo-icon" />
          <span>Celestial</span>
        </Link>

        <nav>
          <Link to="/" className="auth-switch">Home</Link>
          <Link to="/my-bookings" className="auth-switch">My Bookings</Link>
        </nav>
      </header>

      <main className="admin-container">
        <div className="admin-card">
          <span className="eyebrow">ADMINISTRATION</span>
          <h1>Admin Dashboard</h1>
          <p className="auth-description">
            View and manage all Celestial conference room bookings.
          </p>

          {loading && <p>Loading all bookings...</p>}
          {error && <p role="alert">{error}</p>}

          {!loading && !error && bookings.length === 0 && (
            <p>No bookings have been made yet.</p>
          )}

          {!loading && bookings.map((booking) => (
            <div className="admin-booking-card" key={booking.booking_id}>
              <h2>{booking.room}</h2>
              <p><strong>Customer:</strong> {booking.username}</p>
              <p><strong>Email:</strong> {booking.email}</p>
              <p><strong>Location:</strong> {booking.location}</p>
              <p><strong>Date:</strong> {booking.booking_date}</p>
              <p><strong>Temperature:</strong> {booking.temperature}°C</p>
              <p>
                <strong>Price:</strong> £
                {Number(booking.final_price).toFixed(2)}
              </p>
              <p>
                <strong>Status:</strong> {booking.status || 'confirmed'}
              </p>

              {booking.status === 'cancelled' && (
                <>
                  <p><strong>Cancelled by:</strong> {booking.cancelled_by || 'Unknown'}</p>
                  <p>
                    <strong>Cancellation type:</strong>{' '}
                    {booking.cancellation_type || 'Unknown'}
                  </p>
                  <p>
                    <strong>Cancelled at:</strong>{' '}
                    {booking.cancelled_at
                      ? new Date(booking.cancelled_at).toLocaleString()
                      : 'Unknown'}
                  </p>
                </>
              )}

              {booking.status !== 'cancelled' && (
                <button
                  type="button"
                  className="auth-submit"
                  onClick={() => cancelBooking(booking.booking_id)}
                >
                  Cancel Booking
                </button>
              )}
            </div>
          ))}
        </div>
      </main>
    </div>
  )
}

export default AdminDashboard
