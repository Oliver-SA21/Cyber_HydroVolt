import { useState } from "react";
import Login from "./pages/login/Login.jsx";
import Dashboard from "./pages/dashboard/Dashboard.jsx";
import { SimulacionProvider } from "./context/SimulacionContext.jsx";

function App() {
  const [sesionIniciada, setSesionIniciada] = useState(false);

  return (
    <SimulacionProvider>
      {sesionIniciada ? (
        <Dashboard onLogout={() => setSesionIniciada(false)} />
      ) : (
        <Login onLogin={() => setSesionIniciada(true)} />
      )}
    </SimulacionProvider>
  );
}

export default App;
