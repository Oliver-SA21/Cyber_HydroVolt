
import Login from "./pages/login/Login.jsx";
import Dashboard from "./pages/dashboard/Dashboard.jsx";

import { SimulacionProvider } from "./context/SimulacionContext.jsx";
import {
  AuthProvider,
  useAuth,
} from "./context/AuthContext.jsx";

function ContenidoApp() {
  const {
    usuario,
    iniciarSesion,
    cerrarSesion,
    restaurando,
  } = useAuth();

  if (restaurando) {
    return (
      <div
        role="status"
        style={{
          minHeight: "100vh",
          display: "grid",
          placeItems: "center",
          fontFamily: "inherit",
          color: "#0f5fc0",
        }}
      >
        Validando sesión…
      </div>
    );
  }

  return usuario ? (
    <Dashboard
      usuario={usuario}
      onLogout={cerrarSesion}
    />
  ) : (
    <Login onLogin={iniciarSesion} />
  );
}

function App() {
  return (
    <AuthProvider>
      <SimulacionProvider>
        <ContenidoApp />
      </SimulacionProvider>
    </AuthProvider>
  );
}

export default App;