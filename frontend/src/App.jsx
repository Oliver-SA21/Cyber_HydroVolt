import { useState } from "react";
import Login from "./pages/login/Login.jsx";
import Dashboard from "./pages/dashboard/Dashboard.jsx";

function App() {
  // La sesión vive solo en memoria: no se guarda en localStorage/sessionStorage.
  const [usuario, setUsuario] = useState(null);

  return usuario ? (
    <Dashboard usuario={usuario} onLogout={() => setUsuario(null)} />
  ) : (
    <Login onLogin={setUsuario} />
  );
}

export default App;
