import { createContext, useContext, useEffect, useState } from "react";
import { hasPermission } from "../constants/permissions.js";
import { normalizarRol } from "../constants/roles.js";

const AuthContext = createContext(null);

export function AuthProvider({ children }) {
  const [usuario, setUsuario] = useState(null);
  const [verificandoSesion, setVerificandoSesion] = useState(true);

  useEffect(() => {
    let activo = true;
    async function restaurarSesion() {
      try {
        const respuesta = await fetch("/api/auth/me", { credentials: "same-origin" });
        if (respuesta.ok) {
          const datos = await respuesta.json();
          if (activo) setUsuario(datos.usuario);
        }
      } catch (error) {
        console.warn("No se pudo comprobar la sesión:", error);
      } finally {
        if (activo) setVerificandoSesion(false);
      }
    }
    restaurarSesion();
    return () => { activo = false; };
  }, []);

  function iniciarSesion(datosUsuario) {
    if (!datosUsuario) return;
    const rol = normalizarRol(datosUsuario.rol);
    if (!rol) throw new Error("El servidor devolvió un rol no reconocido.");
    setUsuario({ ...datosUsuario, rol });
  }

  async function cerrarSesion() {
    try {
      const respuesta = await fetch("/api/auth/logout", {
        method: "POST",
        credentials: "same-origin",
      });
      if (!respuesta.ok) throw new Error("No se pudo cerrar sesión en el servidor.");
      setUsuario(null);
    } catch (error) {
      console.error(error);
      alert("No se pudo contactar al servidor para cerrar sesión. Vuelve a intentarlo.");
    }
  }

  function puede(permiso) {
    return Boolean(usuario) && hasPermission(usuario.rol, permiso);
  }

  return (
    <AuthContext.Provider value={{
      usuario, iniciarSesion, cerrarSesion, puede,
      autenticado: Boolean(usuario), verificandoSesion,
    }}>
      {children}
    </AuthContext.Provider>
  );
}

export function useAuth() {
  const contexto = useContext(AuthContext);
  if (!contexto) throw new Error("useAuth debe utilizarse dentro de AuthProvider");
  return contexto;
}
