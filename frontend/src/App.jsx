import Login from "./pages/login/Login.jsx";
import Dashboard from "./pages/dashboard/Dashboard.jsx";
import { SimulacionProvider } from "./context/SimulacionContext.jsx";
import { AuthProvider, useAuth } from "./context/AuthContext.jsx";

function ContenidoApp() {
  const { usuario, iniciarSesion, cerrarSesion, verificandoSesion } = useAuth();
  if (verificandoSesion) {
    return <div role="status" style={{ padding: 32, fontFamily: "Inter, sans-serif" }}>Verificando sesión...</div>;
  }
  return usuario
    ? <Dashboard usuario={usuario} onLogout={cerrarSesion} />
    : <Login onLogin={iniciarSesion} />;
}

export default function App() {
  return (
    <AuthProvider>
      <SimulacionProvider>
        <ContenidoApp />
      </SimulacionProvider>
    </AuthProvider>
  );
}
