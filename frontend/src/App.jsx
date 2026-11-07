import { useState } from "react";
import Login from "./pages/login/Login.jsx";
import Dashboard from "./pages/dashboard/Dashboard.jsx";

function App() {
  const [sesionIniciada, setSesionIniciada] = useState(false);

  return sesionIniciada ? (
    <Dashboard onLogout={() => setSesionIniciada(false)} />
  ) : (
    <Login onLogin={() => setSesionIniciada(true)} />
  );
}

export default App;