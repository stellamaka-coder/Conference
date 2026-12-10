
import { useEffect, useState } from 'react'
import { Link } from 'react-router-dom'
import logo from '../assets/Logo.png'
import '../styles/Auth.css'

const ROOM_SERVICE_URL = 'https://didactic-space-dollop-r7665rp9p9g5cwvx5-8002.app.github.dev'

function Rooms() {
  const [rooms, setRooms] = useState([])
  const [loading, setLoading] = useState(true)
  const [error, setError] = useState('')

  useEffect(() => {
    async function fetchRooms() {
      try {
        const response = await fetch(`${ROOM_SERVICE_URL}/rooms`)

        if (!response.ok) {
          throw new Error('Unable to load conference rooms.')
        }

        const data = await response.json()
        setRooms(data.rooms || [])
      } catch (err) {
        setError(err.message)
      } finally {
        setLoading(false)
      }
    }

    fetchRooms()
  }, [])

  return (
    <div className="auth-page">
      <header className="auth-header">
        <Link to="/" className="logo">
          <img src={logo} alt="Celestial Logo" className="logo-icon" />
          <span>Celestial</span>
        </Link>

        <Link to="/" className="auth-switch">
          Back to Home
        </Link>
      </header>

      <main className="auth-container">
        <div style={{ width: '100%', maxWidth: '1100px' }}>
          <span className="eyebrow">FIND YOUR SPACE</span>

          <h1>Explore Conference Rooms</h1>

          <p className="auth-description">
            Find the perfect space for your next meeting or event.
          </p>

          {loading && <p>Loading conference rooms...</p>}

          {error && <p role="alert">{error}</p>}

          {!loading && !error && rooms.length === 0 && (
            <p>No conference rooms are currently available.</p>
          )}

          <div style={{
            display: 'grid',
            gridTemplateColumns: 'repeat(auto-fit, minmax(260px, 1fr))',
            gap: '20px'
          }}>
            {rooms.map((room) => (
              <div
                key={room.id}
                style={{
                  background: 'white',
                  padding: '25px',
                  borderRadius: '14px',
                  border: '1px solid #e8edf5',
                  boxShadow: '0 8px 25px rgba(34,58,100,.05)'
                }}
              >
                <h2>{room.name}</h2>
                <p>Location: {room.location}</p>
                <p>Capacity: {room.capacity} people</p>
                <p>Base price: £{room.base_price}</p>
                <Link
                  to={`/book/${room.id}`}
                  className="auth-button"
                  state={{ room }}
                >
                  Book Room
                </Link>
              </div>
            ))}
          </div>
        </div>
      </main>
    </div>
  )
}

export default Rooms
