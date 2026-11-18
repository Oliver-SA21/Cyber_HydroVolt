import { createContext, useContext, useState } from "react";

import { hasPermission } from "../constants/permissions.js";
import { normalizarRol } from "../constants/roles.js";

const AuthContext = createContext(null);

export function AuthProvider({ children }) {
  const [usuario, setUsuario] = useState(null);

  function iniciarSesion(datosUsuario) {
    if (!datosUsuario) return;

    const rolNormalizado = normalizarRol(datosUsuario.rol);

    if (!rolNormalizado) {
      console.error("Rol de usuario no reconocido:", datosUsuario.rol);
      return;
    }

    setUsuario({
      ...datosUsuario,
      rol: rolNormalizado,
    });
  }

  function cerrarSesion() {
    setUsuario(null);
  }

  function puede(permiso) {
    if (!usuario) return false;

    return hasPermission(usuario.rol, permiso);
  }

  return (
    <AuthContext.Provider
      value={{
        usuario,
        iniciarSesion,
        cerrarSesion,
        puede,
        autenticado: Boolean(usuario),
      }}
    >
      {children}
    </AuthContext.Provider>
  );
}

export function useAuth() {
  const contexto = useContext(AuthContext);

  if (!contexto) {
    throw new Error("useAuth debe utilizarse dentro de AuthProvider");
  }

  return contexto;
}
