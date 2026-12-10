
import { useState } from 'react'
import { Link, useNavigate } from 'react-router-dom'
import logo from '../assets/Logo.png'
import '../styles/Auth.css'

function Login() {
  const navigate = useNavigate()

  const [username, setUsername] = useState('')
  const [password, setPassword] = useState('')
  const [message, setMessage] = useState('')
  const [loading, setLoading] = useState(false)

  async function handleLogin(event) {
    event.preventDefault()
    setMessage('')
    setLoading(true)

    try {
      const formData = new URLSearchParams()
      formData.append('username', username)
      formData.append('password', password)

      const response = await fetch(
        'https://didactic-space-dollop-r7665rp9p9g5cwvx5-8004.app.github.dev/login',
        {
          method: 'POST',
          headers: {
            'Content-Type': 'application/x-www-form-urlencoded',
          },
          body: formData,
        }
      )

      const data = await response.json()

      if (!response.ok) {
        throw new Error(
          typeof data.detail === 'string'
            ? data.detail
            : 'Login failed. Please check your details.'
        )
      }

      // Save the JWT token for authenticated requests
      localStorage.setItem('access_token', data.access_token)
      localStorage.setItem('username', data.username)

      setMessage('Login successful! Redirecting...')

      setTimeout(() => {
        navigate('/')
      }, 1000)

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

        <Link to="/register" className="auth-switch">
          Don't have an account? <strong>Sign up</strong>
        </Link>
      </header>

      <main className="auth-container">
        <div className="auth-card">
          <span className="eyebrow">WELCOME BACK</span>

          <h1>Log in to Celestial</h1>

          <p className="auth-description">
            Welcome back! Please enter your details to access your account.
          </p>

          <form onSubmit={handleLogin}>
            <div className="form-group">
              <label htmlFor="username">Username</label>
              <input
                type="text"
                id="username"
                value={username}
                onChange={(event) => setUsername(event.target.value)}
                placeholder="Enter your username"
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
                placeholder="Enter your password"
                required
              />
            </div>

            {message && <p role="status">{message}</p>}

            <button
              type="submit"
              className="auth-submit"
              disabled={loading}
            >
              {loading ? 'Logging in...' : 'Log in'}
            </button>
          </form>

          <p className="auth-bottom">
            New to Celestial? <Link to="/register">Create an account</Link>
          </p>
        </div>
      </main>
    </div>
  )
}

export default Login
