import React from 'react';
import { BrowserRouter as Router, Routes, Route, Navigate } from 'react-router-dom';
import { QueryClient, QueryClientProvider } from '@tanstack/react-query';
import { ThemeProvider, createTheme, CssBaseline } from '@mui/material';

// Pages (to be created)
// import Home from './pages/Home';
// import Chat from './pages/Chat';
// import Documents from './pages/Documents';
// import Login from './pages/Login';
// import Settings from './pages/Settings';

// Components (to be created)
// import Layout from './components/Layout/Layout';
// import PrivateRoute from './components/Common/PrivateRoute';

// Create React Query client
const queryClient = new QueryClient({
  defaultOptions: {
    queries: {
      refetchOnWindowFocus: false,
      retry: 1,
      staleTime: 5 * 60 * 1000, // 5 minutes
    },
  },
});

// Create MUI theme
const theme = createTheme({
  palette: {
    mode: 'dark',
    primary: {
      main: '#76B900', // NVIDIA green
    },
    secondary: {
      main: '#00A8E1',
    },
    background: {
      default: '#0A0A0A',
      paper: '#1A1A1A',
    },
  },
  typography: {
    fontFamily: '"Inter", "Roboto", "Helvetica", "Arial", sans-serif',
  },
  components: {
    MuiButton: {
      styleOverrides: {
        root: {
          textTransform: 'none',
          borderRadius: 8,
        },
      },
    },
    MuiPaper: {
      styleOverrides: {
        root: {
          borderRadius: 12,
        },
      },
    },
  },
});

function App() {
  return (
    <QueryClientProvider client={queryClient}>
      <ThemeProvider theme={theme}>
        <CssBaseline />
        <Router>
          <div className="App">
            <Routes>
              {/* Public routes */}
              <Route path="/" element={
                <div style={{ 
                  display: 'flex', 
                  flexDirection: 'column', 
                  alignItems: 'center', 
                  justifyContent: 'center', 
                  height: '100vh',
                  textAlign: 'center',
                  padding: '20px'
                }}>
                  <h1 style={{ 
                    color: '#76B900', 
                    fontSize: '3rem',
                    marginBottom: '1rem'
                  }}>
                    🚀 NVIDIA AI Platform
                  </h1>
                  <p style={{ 
                    color: '#888',
                    fontSize: '1.2rem',
                    maxWidth: '600px',
                    lineHeight: '1.6'
                  }}>
                    Production-ready AI platform with NVIDIA Nemotron LLM
                    <br />
                    Featuring RAG, Agent Framework, and Advanced Security
                  </p>
                  <div style={{ marginTop: '2rem' }}>
                    <p style={{ color: '#aaa' }}>
                      📚 <a href="/docs" style={{ color: '#76B900' }}>API Documentation</a>
                      {' | '}
                      💬 <a href="/chat" style={{ color: '#76B900' }}>Chat Interface</a>
                      {' | '}
                      📄 <a href="/documents" style={{ color: '#76B900' }}>Documents</a>
                    </p>
                  </div>
                  <div style={{ 
                    marginTop: '3rem', 
                    padding: '20px', 
                    background: '#1A1A1A',
                    borderRadius: '12px',
                    maxWidth: '800px'
                  }}>
                    <h3 style={{ color: '#76B900', marginBottom: '1rem' }}>
                      🎯 Key Features
                    </h3>
                    <ul style={{ 
                      textAlign: 'left', 
                      color: '#aaa',
                      listStyle: 'none',
                      padding: 0
                    }}>
                      <li>✅ NVIDIA Nemotron 340B LLM Integration</li>
                      <li>✅ RAG with Vector Database (Qdrant)</li>
                      <li>✅ Streaming & Non-Streaming Responses</li>
                      <li>✅ JWT Authentication & RBAC</li>
                      <li>✅ Document Processing (PDF, DOCX, TXT, CSV)</li>
                      <li>✅ Agent Framework with Tools</li>
                      <li>✅ Conversation Memory Management</li>
                      <li>✅ Production-Grade Security</li>
                      <li>✅ Kubernetes Deployment Ready</li>
                      <li>✅ Comprehensive Monitoring</li>
                    </ul>
                  </div>
                </div>
              } />
              
              {/* Add more routes here as components are created */}
              {/* <Route path="/login" element={<Login />} /> */}
              {/* <Route path="/chat" element={<PrivateRoute><Chat /></PrivateRoute>} /> */}
              {/* <Route path="/documents" element={<PrivateRoute><Documents /></PrivateRoute>} /> */}
              {/* <Route path="/settings" element={<PrivateRoute><Settings /></PrivateRoute>} /> */}
              
              {/* Fallback route */}
              <Route path="*" element={<Navigate to="/" replace />} />
            </Routes>
          </div>
        </Router>
      </ThemeProvider>
    </QueryClientProvider>
  );
}

export default App;
