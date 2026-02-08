import React from 'react'
import ReactDOM from 'react-dom/client'
import { BrowserRouter } from 'react-router-dom'
import { GlobalThemeProvider } from './contexts/GlobalThemeContext.jsx'
import App from './App.jsx'
import './styles/global-theme.css'
import './styles/index.css'
import './styles/index-theme-overrides.css'

ReactDOM.createRoot(document.getElementById('root')).render(
  <React.StrictMode>
    <GlobalThemeProvider>
      <BrowserRouter>
        <App />
      </BrowserRouter>
    </GlobalThemeProvider>
  </React.StrictMode>,
)
