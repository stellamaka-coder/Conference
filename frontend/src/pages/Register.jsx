
import { useState } from 'react'
import { Link, useNavigate } from 'react-router-dom'
import logo from '../assets/Logo.png'
import '../styles/Auth.css'

function Register() {
  const navigate = useNavigate()

  const [name, setName] = useState('')
  const [email, setEmail] = useState('')
  const [password, setPassword] = useState('')
  const [message, setMessage] = useState('')
  const [loading, setLoading] = useState(false)

  async function handleRegister(event) {
    event.preventDefault()
    setMessage('')
    setLoading(true)

    try {
      const response = await fetch(
        'https://didactic-space-dollop-r7665rp9p9g5cwvx5-8004.app.github.dev/register',
        {
          method: 'POST',
          headers: {
            'Content-Type': 'application/json',
          },
          body: JSON.stringify({
            username: name,
            email,
            password,
          }),
        }
      )

      const data = await response.json()

      if (!response.ok) {
        const errorMessage = Array.isArray(data.detail)
          ? data.detail.map((error) => error.msg).join(', ')
          : typeof data.detail === 'string'
            ? data.detail
            : JSON.stringify(data.detail || data)

        throw new Error(errorMessage || 'Registration failed.')
      }

      setMessage('Account created successfully! Redirecting to login...')

      setTimeout(() => {
        navigate('/login')
      }, 1500)
    } catch (error) {
      setMessage(error.message || 'Unable to connect to the server.')
    } finally {
      setLoading(false)
    }
  }

  return (
    <div className="auth-page">
      <header className="auth-header">
        <Link to="/" className="logo">
          <img src={logo} alt="Celestial Logo" className="logo-icon" />
          <span>Celestial</span>
        </Link>

        <Link to="/login" className="auth-switch">
          Already have an account? <strong>Log in</strong>
        </Link>
      </header>

      <main className="auth-container">
        <div className="auth-card">
          <span className="eyebrow">GET STARTED</span>
          <h1>Create your account</h1>

          <p className="auth-description">
            Join Celestial and find the perfect conference space for your team.
          </p>

          <form onSubmit={handleRegister}>
            <div className="form-group">
              <label htmlFor="name">Full name</label>
              <input
                type="text"
                id="name"
                value={name}
                onChange={(event) => setName(event.target.value)}
                placeholder="Enter your full name"
                required
              />
            </div>

            <div className="form-group">
              <label htmlFor="email">Email address</label>
              <input
                type="email"
                id="email"
                value={email}
                onChange={(event) => setEmail(event.target.value)}
                placeholder="Enter your email"
                required
              />
            </div>

            <div className="form-group">
              <label htmlFor="password">Password</label>
              <input
                type="password"
                id="password"
                value={password}
                onChange={(event) => setPassword(event.target.value)}
                placeholder="Create a password"
                minLength={8}
                required
              />
            </div>

            {message && <p role="status">{message}</p>}

            <button
              type="submit"
              className="auth-submit"
              disabled={loading}
            >
              {loading ? 'Creating account...' : 'Create account'}
            </button>
          </form>

          <p className="auth-bottom">
            Already registered? <Link to="/login">Log in</Link>
          </p>
        </div>
      </main>
    </div>
  )
}

export default Register
